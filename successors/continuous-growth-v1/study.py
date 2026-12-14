"""Captured basis discovery; exact complete-case continuity certificates."""
import argparse
from fractions import Fraction as F
import json
import time
import model
import record
import simplex
import sources


def proposal(index, lay, rows, p, mode):
    selection = record.HERE/'results/proposals'/f'c{index}-selection.json'
    if mode == 'replay':
        chosen = record.load(selection)
        for r in chosen['attempts']:
            assert record.sha(record.HERE/r['path']) == r['sha256']
        obj = record.load(record.HERE/chosen['attempts'][-1]['path'])
        x, dual = model.reconstruct(lay, rows, obj)
        return x, dual, {'selection_path': str(selection.relative_to(record.HERE)), 'selection_sha256': record.sha(selection),
            'selected_attempt': chosen['selected_attempt'], 'attempt_count': len(chosen['attempts'])}
    attempts = []
    variables = lay['variables']
    A = [[r['coefficients'].get(n, F(0)) for n in variables] for r in rows]
    b = [r['bound'] for r in rows]
    c = [F(-1) if n == 'E' else F(0) for n in variables]
    for j, epsilon in enumerate(p['discovery_epsilons']):
        path = record.HERE/'results/proposals'/f'c{index}-a{j}.json'
        try:
            engine = simplex.Tableau(A, b, c, float(epsilon), p['maximum_float_pivots_per_attempt'])
            _, active, basic = engine.solve()
            obj = {'epsilon': epsilon, 'floating_pivots': engine.pivots, 'active_row_ids': [rows[i]['row_id'] for i in active],
                'basic_variable_ids': [variables[i] for i in basic], 'floating_discovery_replayed': False}
        except (ValueError, OverflowError, ZeroDivisionError) as e:
            obj = {'epsilon': epsilon, 'floating_error': str(e), 'floating_discovery_replayed': False}
        record.write(path, obj)
        entry = {'path': str(path.relative_to(record.HERE)), 'sha256': record.sha(path)}
        try:
            assert 'floating_error' not in obj
            x, dual = model.reconstruct(lay, rows, obj)
        except (AssertionError, ValueError, KeyError, ZeroDivisionError) as e:
            attempts.append({**entry, 'rational_validation': 'REFUSED', 'reason': str(e)})
            continue
        attempts.append({**entry, 'rational_validation': 'PASS'})
        record.write(selection, {'selected_attempt': j, 'attempts': attempts, 'discovery_scope': 'floating basis only;exact primal/dual equality decides the optimum'})
        return x, dual, {'selection_path': str(selection.relative_to(record.HERE)), 'selection_sha256': record.sha(selection),
            'selected_attempt': j, 'attempt_count': len(attempts)}
    raise ValueError('no exactly certifiable basis in registered attempts')


def compose(lay, rows, earlier):
    E = max(F(r['minimum_adjustment_mm']) for r in earlier)
    x = dict.fromkeys(lay['variables'], F(0))
    x['E'] = E
    group_values = {}
    for r in earlier:
        primal = r['primal_vector']
        for g in r['layout']['groups']:
            group_values[g['scope'], g['gamma']] = F(primal[g['variable']])
        for b in r['layout']['blocks']:
            x[b['variable']] = F(primal[b['variable']])+E-F(r['minimum_adjustment_mm'])
    for g in lay['groups']:
        x[g['variable']] = group_values[g['scope'], g['gamma']]
    limiting = max(earlier, key=lambda r: F(r['minimum_adjustment_mm']))
    by_id = {r['row_id']: r for r in rows}
    dual = [{**by_id[r['row_id']], 'weight': F(r['weight'])} for r in limiting['dual_support']]
    model.validate(lay, rows, x, dual)
    return x, dual, {'composed_from': [r['case_id'] for r in earlier], 'limiting_record_case': limiting['case_id'], 'floating_discovery': False}


def execute(p, mode):
    began = time.monotonic()
    manifest, blocks, ledger = sources.cohort()
    parent = record.parent()
    assert record.pack(manifest) == parent['source_manifest'] and ledger == parent['slot_ledger']
    parent_cases = {r['case_id']: r for r in parent['cases']}
    cases = []
    for index, spec in enumerate(sources.specifications()):
        lay, rows = model.row_list(spec, blocks, parent['block_hulls'])
        assert len(lay['variables']) <= p['maximum_variables'] and len(rows) <= p['maximum_discovery_constraints']
        if index == 2:
            x, dual, binding = compose(lay, rows, cases[:2])
        else:
            x, dual, binding = proposal(index, lay, rows, p, mode)
        witnesses = model.witness(spec, lay, x, blocks)
        old = parent_cases[spec['parent_case_id']]
        assert x['E'] >= F(old['minimum_adjustment_mm'])
        cases.append({**spec, 'layout': lay, 'minimum_adjustment_mm': x['E'], 'primal_vector': x, 'dual_support': dual,
            'dual_bound_mm': -sum(r['weight']*r['bound'] for r in dual), 'reduced_constraint_count': len(rows),
            'proposal_binding': binding, 'witness': witnesses,
            'accepted_parent_minimum_mm': old['minimum_adjustment_mm'], 'continuity_extra_allowance_mm': x['E']-F(old['minimum_adjustment_mm']),
            'screens': [{'allowance_mm': cap, 'compatible': x['E'] <= F(cap)} for cap in p['screens_mm']]})
        assert time.monotonic()-began < p['phase_wall_seconds']
    comparisons = [{'relaxed_case': r['parent_case_id'], 'restricted_case': r['case_id'], 'extra_allowance_mm': r['continuity_extra_allowance_mm'],
        'strict_increase': r['continuity_extra_allowance_mm'] > 0} for r in cases]
    extra = cases[3]['minimum_adjustment_mm']-cases[2]['minimum_adjustment_mm']
    assert extra >= 0
    comparisons.append({'relaxed_case': cases[2]['case_id'], 'restricted_case': cases[3]['case_id'], 'extra_allowance_mm': extra, 'strict_increase': extra > 0})
    counts = {'source_rows': sum(m['rows'] for m in manifest), 'source_numeric_cells': sum(m['numeric_cells'] for m in manifest),
        'observed_blocks': len(blocks), 'planned_slots': len(ledger), 'absent_slots': sum(r['status'] == 'NOT_OBSERVED' for r in ledger),
        'accepted_parent_cases': len(parent['cases']), 'new_cases': len(cases), 'floating_discovery_cases': 3, 'composed_pooled_controls': 1,
        'captured_basis_attempts': sum(r['proposal_binding'].get('attempt_count', 0) for r in cases),
        'refused_basis_attempts': sum(max(0, r['proposal_binding'].get('attempt_count', 0)-1) for r in cases),
        'full_source_prediction_checks': sum(r['witness']['source_point_checks'] for r in cases),
        'continuous_bridges': sum(len(r['witness']['bridges']) for r in cases), 'block_primal_roles': sum(len(r['witness']['blocks']) for r in cases),
        'dual_support_rows': sum(len(r['dual_support']) for r in cases), 'screens': 4*len(p['screens_mm']),
        'compatible_screens': sum(s['compatible'] for r in cases for s in r['screens']), 'nested_contrasts': len(comparisons),
        'strict_extra_allowance_contrasts': sum(r['strict_increase'] for r in comparisons)}
    assert (counts['source_rows'], counts['source_numeric_cells'], counts['full_source_prediction_checks'], counts['continuous_bridges']) == (16777, 100662, 50331, 132)
    return {'status': 'PASS', 'version': record.VERSION, 'parent_pins': record.PINS, 'source_manifest': manifest, 'slot_ledger': ledger,
        'accepted_parent_case_ledger': [{k: r[k] for k in ['case_id', 'family', 'sharing', 'ordering', 'minimum_adjustment_mm']} for r in parent['cases']],
        'cases': cases, 'contrasts': comparisons, 'counts': counts, 'limits': p['limits'],
        'floating_discovery_replayed': False, 'exact_basis_and_certificate_replay': True,
        'timing_class': p['timing_class'], 'unit_roles': p['unit_roles']}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    a = cli.parse_args()
    p = record.checked(a.freeze_sha256)
    target = record.HERE/'results/study.json'
    if a.mode == 'capture':
        record.write(record.HERE/'results/first-study-attempt.json', {'freeze_sha256': a.freeze_sha256, 'preserve_on_failure': True})
    else:
        assert record.sha(target) == a.study_sha256
    obj = execute(p, a.mode)
    if a.mode == 'capture':
        record.write(target, obj)
    else:
        assert target.read_bytes() == record.encoded(obj)
    print(json.dumps({'status': 'PASS', 'study_sha256': record.sha(target), 'counts': obj['counts']}))
