"""Independent lexical input, continuous primal and exact source-dual audit."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import sys
import time
import record


def read_sources():
    return record.module('_continuous_old_lexical', record.PARENT/'audit.py').read_sources()


def specs():
    result = []
    for name in record.NAMES:
        result.append({'case_id': name+':continuous_ordered', 'records': [name], 'sharing': 'record', 'parent_case_id': name+':gamma_ordered'})
    result += [{'case_id': 'pooled:record_continuous_ordered', 'records': record.NAMES, 'sharing': 'record', 'parent_case_id': 'pooled:record_gamma_ordered'},
        {'case_id': 'pooled:shared_continuous_ordered', 'records': record.NAMES, 'sharing': 'shared', 'parent_case_id': 'pooled:gamma_ordered'}]
    return result


def layout_for(spec, blocks):
    chosen = [b for b in blocks if b['record'] in spec['records']]
    pairs = sorted(set(('all' if spec['sharing'] == 'shared' else b['record'], b['gamma']) for b in chosen))
    groups = [{'variable': 'r'+str(i), 'scope': scope, 'gamma': str(gamma)} for i, (scope, gamma) in enumerate(pairs)]
    metas = []
    for i, b in enumerate(blocks):
        if b['record'] not in spec['records']:
            continue
        scope = 'all' if spec['sharing'] == 'shared' else b['record']
        g = next(g for g in groups if g['scope'] == scope and F(g['gamma']) == b['gamma'])
        metas.append({'block_id': b['block_id'], 'record': b['record'], 'block_number': b['block_number'], 'variable': 'z'+str(i),
            'rate_variable': g['variable'], 'gamma': str(b['gamma']), 'origin_N': b['points'][0][1], 'first_y_mm': F(b['points'][0][2], 10000)})
    return {'variables': ['E']+[b['variable'] for b in metas]+[g['variable'] for g in groups], 'groups': groups, 'blocks': metas}


def constraint(ref, lay, blocks):
    source = {b['block_id']: b for b in blocks}
    meta = {b['block_id']: b for b in lay['blocks']}
    terms = {}
    def add(n, v):
        terms[n] = terms.get(n, F(0))+v
    kind = ref['kind']
    if kind in ['OBS_UPPER', 'OBS_LOWER']:
        b = source[ref['block_id']]
        m = meta[b['block_id']]
        index, n, y = next(r for r in b['points'] if r[0] == ref['source_row'])
        slope = F(n-m['origin_N'])/1000
        delta = F(y, 10000)-F(m['first_y_mm'])
        sign = F(1) if kind == 'OBS_UPPER' else F(-1)
        add(m['variable'], sign)
        add(m['rate_variable'], sign*slope)
        if sign == 1:
            add('E', F(-2))
        answer = {'row_id': 'O:'+m['variable']+':'+str(index)+(':'+('U' if sign == 1 else 'L')),
            'kind': kind, 'block_id': b['block_id'], 'source_row': index, 'bound': sign*delta}
    elif kind in ['BRIDGE_UPPER', 'BRIDGE_LOWER']:
        l, r = meta[ref['left_block']], meta[ref['right_block']]
        assert l['record'] == r['record'] and l['block_number']+1 == r['block_number']
        last = source[l['block_id']]['points'][-1][1]
        first = r['origin_N']
        assert first > last
        sign = F(1) if kind == 'BRIDGE_UPPER' else F(-1)
        lower, higher = (l, r) if F(l['gamma']) <= F(r['gamma']) else (r, l)
        add(r['variable'], sign)
        add(l['variable'], -sign)
        add(l['rate_variable'], -sign*F(last-l['origin_N'], 1000))
        add((higher if sign == 1 else lower)['rate_variable'], -sign*F(first-last, 1000))
        answer = {'row_id': 'G:'+l['variable']+(':'+('U' if sign == 1 else 'L')), 'kind': kind,
            'left_block': l['block_id'], 'right_block': r['block_id'], 'bound': -sign*(F(r['first_y_mm'])-F(l['first_y_mm']))}
    else:
        assert kind == 'RATE_ORDER'
        groups = [g for g in lay['groups'] if g['scope'] == ref['scope']]
        i = next(i for i, g in enumerate(groups) if g['gamma'] == ref['lower_gamma'])
        assert i+1 < len(groups) and groups[i+1]['gamma'] == ref['upper_gamma']
        add(groups[i]['variable'], F(1))
        add(groups[i+1]['variable'], F(-1))
        answer = {'row_id': 'R:'+ref['scope']+':'+ref['lower_gamma']+':'+ref['upper_gamma'], 'kind': kind,
            'scope': ref['scope'], 'lower_gamma': ref['lower_gamma'], 'upper_gamma': ref['upper_gamma'], 'bound': F(0)}
    answer['coefficients'] = {n: v for n, v in terms.items() if v}
    return answer


def verify_case(case, spec, blocks, parent, p):
    assert all(case[k] == v for k, v in spec.items())
    lay = layout_for(spec, blocks)
    assert case['layout'] == record.pack(lay)
    expected_rows = 2*sum(len(parent['block_hulls'][b['block_id']]) for b in lay['blocks'])+2*(len(lay['blocks'])-len(spec['records']))
    expected_rows += sum(g['scope'] == h['scope'] for g, h in zip(lay['groups'], lay['groups'][1:]))
    assert case['reduced_constraint_count'] == expected_rows and len(lay['variables']) <= p['maximum_variables']
    x = {n: F(v) for n, v in case['primal_vector'].items()}
    assert set(x) == set(lay['variables']) and min(x.values()) >= 0
    E = F(case['minimum_adjustment_mm'])
    assert E == x['E']
    for g, h in zip(lay['groups'], lay['groups'][1:]):
        if g['scope'] == h['scope']:
            assert x[g['variable']] <= x[h['variable']]
    rates = {g['variable']: x[g['variable']]/1000 for g in lay['groups']}
    assert case['witness']['rates_mm_cycle'] == record.pack(rates)
    source = {b['block_id']: b for b in blocks}
    predicted_blocks = []
    tape = record.hashlib.sha256()
    point_checks = 0
    for m in lay['blocks']:
        b = source[m['block_id']]
        beta = F(m['first_y_mm'])-E+x[m['variable']]
        rate = rates[m['rate_variable']]
        worst, row = F(-1), None
        for index, n, integer_y in b['points']:
            predicted = beta+(n-m['origin_N'])*rate
            residual = predicted-F(integer_y, 10000)
            assert abs(residual) <= E
            if abs(residual) > worst:
                worst, row = abs(residual), index
            tape.update(record.encoded({'record': b['record'], 'source_row': index, 'N': n, 'prediction': predicted, 'residual': residual}))
            point_checks += 1
        predicted_blocks.append({'block_id': b['block_id'], 'rate_variable': m['rate_variable'], 'origin_N': m['origin_N'],
            'intercept_mm': beta, 'rate_mm_cycle': rate, 'maximum_residual_mm': worst, 'worst_source_row': row})
    witness = case['witness']
    assert witness['blocks'] == record.pack(predicted_blocks) and witness['source_point_checks'] == point_checks and witness['prediction_stream_sha256'] == tape.hexdigest()
    by_id = {b['block_id']: b for b in predicted_blocks}
    bridges = []
    for name in spec['records']:
        local = [b for b in lay['blocks'] if b['record'] == name]
        for left, right in zip(local, local[1:]):
            a, b = by_id[left['block_id']], by_id[right['block_id']]
            lower, upper = source[left['block_id']]['points'][-1][1], right['origin_N']
            v, w = a['rate_mm_cycle'], b['rate_mm_cycle']
            yleft = a['intercept_mm']+(lower-left['origin_N'])*v
            yright = b['intercept_mm']
            delta = yright-yleft
            assert min(v, w)*(upper-lower) <= delta <= max(v, w)*(upper-lower)
            at = F(lower+upper, 2) if v == w else (yright-yleft+v*lower-w*upper)/(v-w)
            assert lower <= at <= upper
            value = yleft+(at-lower)*v
            assert value == yright-(upper-at)*w
            bridges.append({'left_block': left['block_id'], 'right_block': right['block_id'], 'gap_lower_N': lower, 'gap_upper_N': upper,
                'chosen_switch_N': at, 'coordinate_at_switch_mm': value, 'equal_rates_any_switch': v == w, 'physical_switch_identified': False})
    assert witness['bridges'] == record.pack(bridges)
    dual = case['dual_support']
    assert dual and len({r['row_id'] for r in dual}) == len(dual)
    sums = dict.fromkeys(lay['variables'], F(0))
    bound = F(0)
    for r in dual:
        actual = constraint(r, lay, blocks)
        weight = F(r['weight'])
        assert weight > 0 and r == record.pack({**actual, 'weight': weight})
        for n, value in actual['coefficients'].items():
            sums[n] += weight*value
        bound -= weight*actual['bound']
    assert all(value >= (F(-1) if n == 'E' else F(0)) for n, value in sums.items())
    assert bound == E == F(case['dual_bound_mm'])
    old = next(r for r in parent['cases'] if r['case_id'] == spec['parent_case_id'])
    assert case['accepted_parent_minimum_mm'] == old['minimum_adjustment_mm']
    assert E >= F(old['minimum_adjustment_mm']) and F(case['continuity_extra_allowance_mm']) == E-F(old['minimum_adjustment_mm'])
    assert case['screens'] == [{'allowance_mm': cap, 'compatible': E <= F(cap)} for cap in p['screens_mm']]
    return point_checks, len(bridges)


def verify(d, p):
    forbidden = {record.HERE/n for n in ['sources.py', 'model.py', 'simplex.py', 'study.py']}
    assert all(not getattr(m, '__file__', None) or Path(m.__file__).resolve() not in forbidden for m in list(sys.modules.values()))
    began = time.monotonic()
    assert d['status'] == 'PASS' and d['version'] == record.VERSION and d['parent_pins'] == record.PINS
    assert all(d[k] == p[k] for k in ['limits', 'timing_class', 'unit_roles'])
    assert d['floating_discovery_replayed'] is False and d['exact_basis_and_certificate_replay'] is True
    manifest, blocks, ledger = read_sources()
    parent = record.parent()
    assert d['source_manifest'] == parent['source_manifest'] == record.pack(manifest) and d['slot_ledger'] == parent['slot_ledger'] == ledger
    assert d['accepted_parent_case_ledger'] == [{k: r[k] for k in ['case_id', 'family', 'sharing', 'ordering', 'minimum_adjustment_mm']} for r in parent['cases']]
    assert len(d['cases']) == 4
    points = bridges = attempts = refused_attempts = 0
    for index, (case, spec) in enumerate(zip(d['cases'], specs(), strict=True)):
        a, b = verify_case(case, spec, blocks, parent, p)
        points += a
        bridges += b
        binding = case['proposal_binding']
        if index == 2:
            earlier = d['cases'][:2]
            limiting = max(earlier, key=lambda r: F(r['minimum_adjustment_mm']))
            assert F(case['minimum_adjustment_mm']) == max(F(r['minimum_adjustment_mm']) for r in earlier)
            assert binding == {'composed_from': [r['case_id'] for r in earlier], 'limiting_record_case': limiting['case_id'], 'floating_discovery': False}
        else:
            path = record.HERE/binding['selection_path']
            assert path.resolve().is_relative_to(record.HERE/'results/proposals') and record.sha(path) == binding['selection_sha256']
            selection = record.load(path)
            assert selection['selected_attempt'] == binding['selected_attempt'] and len(selection['attempts']) == binding['attempt_count'] == selection['selected_attempt']+1
            assert selection['attempts'][-1]['rational_validation'] == 'PASS'
            for r in selection['attempts']:
                target = record.HERE/r['path']
                assert target.resolve().is_relative_to(record.HERE/'results/proposals') and record.sha(target) == r['sha256']
            attempts += binding['attempt_count']
            refused_attempts += binding['attempt_count']-1
        assert time.monotonic()-began < p['phase_wall_seconds']
    contrasts = [{'relaxed_case': r['parent_case_id'], 'restricted_case': r['case_id'], 'extra_allowance_mm': r['continuity_extra_allowance_mm'],
        'strict_increase': F(r['continuity_extra_allowance_mm']) > 0} for r in d['cases']]
    extra = F(d['cases'][3]['minimum_adjustment_mm'])-F(d['cases'][2]['minimum_adjustment_mm'])
    assert extra >= 0
    contrasts.append({'relaxed_case': d['cases'][2]['case_id'], 'restricted_case': d['cases'][3]['case_id'], 'extra_allowance_mm': str(extra), 'strict_increase': extra > 0})
    assert d['contrasts'] == contrasts
    counts = {'source_rows': 16777, 'source_numeric_cells': 100662, 'observed_blocks': 46, 'planned_slots': 52, 'absent_slots': 6,
        'accepted_parent_cases': 57, 'new_cases': 4, 'floating_discovery_cases': 3, 'composed_pooled_controls': 1,
        'captured_basis_attempts': attempts, 'refused_basis_attempts': refused_attempts, 'full_source_prediction_checks': points,
        'continuous_bridges': bridges, 'block_primal_roles': sum(len(r['witness']['blocks']) for r in d['cases']),
        'dual_support_rows': sum(len(r['dual_support']) for r in d['cases']), 'screens': 4*len(p['screens_mm']),
        'compatible_screens': sum(s['compatible'] for r in d['cases'] for s in r['screens']), 'nested_contrasts': 5,
        'strict_extra_allowance_contrasts': sum(r['strict_increase'] for r in contrasts)}
    assert (points, bridges) == (50331, 132) and d['counts'] == counts
    return {'status': 'PASS', 'version': record.VERSION, 'study_sha256': record.hashlib.sha256(record.encoded(d)).hexdigest(),
        'counts': counts, 'optimizer_or_primary_matrix_imported': False, 'full_source_primals_and_source_duals_checked': True,
        'floating_discovery_replayed': False, 'old_source_lexical_reader_reused': True, 'physical_validation': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    a = cli.parse_args()
    p = record.checked(a.freeze_sha256)
    assert record.sha(record.HERE/'results/study.json') == a.study_sha256
    if a.mode == 'capture':
        record.write(record.HERE/'results/first-audit-attempt.json', {'freeze_sha256': a.freeze_sha256, 'study_sha256': a.study_sha256, 'preserve_on_failure': True})
    obj = verify(record.load(record.HERE/'results/study.json'), p)
    target = record.HERE/'results/audit.json'
    if a.mode == 'capture':
        record.write(target, obj)
    else:
        assert record.sha(target) == a.audit_sha256 and target.read_bytes() == record.encoded(obj)
    print(json.dumps({'status': 'PASS', 'audit_sha256': record.sha(target), 'counts': obj['counts']}))
