"""Independent lexical source, optimal-face inequality and interior profile audit."""
import argparse
from fractions import Fraction as F
from pathlib import Path
import sys
import time
import record

def face(case, lay, blocks, ancestor):
    equations = {'optimal_E': ({'E': F(1)}, F(case['minimum_adjustment_mm']))}
    sums = dict.fromkeys(lay['variables'], F(0))
    total = F(0)
    for r in case['dual_support']:
        actual = ancestor.constraint(r, lay, blocks)
        w = F(r['weight'])
        assert w > 0 and r == record.pack({**actual, 'weight': w})
        equations[r['row_id']] = (actual['coefficients'], actual['bound'])
        total -= w*actual['bound']
        for n, v in actual['coefficients'].items():
            sums[n] += w*v
    assert total == F(case['minimum_adjustment_mm'])
    for n, value in sums.items():
        reduced = value+(1 if n == 'E' else 0)
        assert reduced >= 0
        if reduced > 0:
            equations['zero:'+n] = ({n: F(1)}, F(0))
    return equations

def certificate(proof, old, lay, blocks, ancestor):
    equations = face(old, lay, blocks, ancestor)
    edge = next(r for r in old['dual_support'] if r['row_id'] == proof['forced_tight_edge'])
    assert edge['kind'] in ['BRIDGE_LOWER', 'BRIDGE_UPPER'] and F(edge['weight']) > 0
    kind = 'BRIDGE_UPPER' if edge['kind'] == 'BRIDGE_LOWER' else 'BRIDGE_LOWER'
    opposite = ancestor.constraint({**edge, 'kind': kind}, lay, blocks)
    assert record.pack(opposite) == proof['opposite']
    assert proof['equality_weights'] and set(proof['equality_weights']) <= set(equations)
    combined = dict.fromkeys(lay['variables'], F(0))
    bound = F(0)
    for label, value in proof['equality_weights'].items():
        weight = F(value)
        assert weight != 0
        terms, rhs = equations[label]
        bound += weight*rhs
        for n, v in terms.items():
            combined[n] += weight*v
    assert set(proof['nonnegative_variable_weights']) <= set(lay['variables'])
    for n, value in proof['nonnegative_variable_weights'].items():
        assert F(value) > 0
        combined[n] -= F(value)
    assert combined == {n: opposite['coefficients'].get(n, F(0)) for n in lay['variables']}
    margin = opposite['bound']-bound
    assert margin > 0 and margin == F(proof['opposite_slack_lower_bound_mm'])
    assert proof['all_closed_optima'] is True and proof['conclusion'] == 'infimum_not_attained'
    trace = proof['search']
    assert trace['method'] == 'exact_RREF_then_nonpositive_remainder' and trace['selected_column_order'] in [0, 1, 2]
    assert trace['attempts'] and len(trace['attempts']) <= 3*len(old['dual_support'])
    for a in trace['attempts']:
        assert a['column_order'] in [0, 1, 2]
        assert a['edge'] in {r['row_id'] for r in old['dual_support'] if r['kind'].startswith('BRIDGE_')}
        assert a['accepted'] == (a['nonpositive_remainder'] and F(a['margin_mm']) > 0)
    assert all(not a['accepted'] for a in trace['attempts'][:-1])
    assert trace['attempts'][-1] == {'column_order': trace['selected_column_order'], 'edge': edge['row_id'],
                                    'nonpositive_remainder': True, 'margin_mm': str(margin), 'accepted': True}
    return margin

def evaluate(old, lay, blocks, x, strict):
    assert set(x) == set(lay['variables']) and all(v >= 0 for v in x.values())
    for a, b in zip(lay['groups'], lay['groups'][1:]):
        if a['scope'] == b['scope']:
            assert x[a['variable']] <= x[b['variable']]
    rates = {g['variable']: x[g['variable']]/1000 for g in lay['groups']}
    items = {b['block_id']: b for b in blocks}
    fitted = []
    digest = record.hashlib.sha256()
    count = 0
    for m in lay['blocks']:
        y0 = F(m['first_y_mm'])-x['E']+x[m['variable']]
        rate = rates[m['rate_variable']]
        worst, first = F(-1), None
        for idx, n, y in items[m['block_id']]['points']:
            prediction = y0+rate*(n-m['origin_N'])
            residual = prediction-F(y, 10000)
            assert abs(residual) <= x['E']
            if abs(residual) > worst:
                worst, first = abs(residual), idx
            digest.update(record.encoded({'record': m['record'], 'source_row': idx, 'N': n,
                                          'prediction': prediction, 'residual': residual}))
            count += 1
        fitted.append({'block_id': m['block_id'], 'rate_variable': m['rate_variable'], 'origin_N': m['origin_N'],
                       'intercept_mm': y0, 'rate_mm_cycle': rate, 'maximum_residual_mm': worst, 'worst_source_row': first})
    by_id = {b['block_id']: b for b in fitted}
    bridges = []
    for name in old['records']:
        local = [m for m in lay['blocks'] if m['record'] == name]
        for l, r in zip(local, local[1:]):
            a, b = by_id[l['block_id']], by_id[r['block_id']]
            NL, NR = items[l['block_id']]['points'][-1][1], r['origin_N']
            assert NR > NL
            v, w = a['rate_mm_cycle'], b['rate_mm_cycle']
            YL, YR = a['intercept_mm']+v*(NL-l['origin_N']), b['intercept_mm']
            lower, upper = (YR-YL)-(NR-NL)*min(v, w), (NR-NL)*max(v, w)-(YR-YL)
            assert lower >= 0 and upper >= 0
            if v == w:
                assert lower == upper == 0
                at = F(NL+NR, 2)
            else:
                if strict:
                    assert lower > 0 and upper > 0
                at = (YR-YL+v*NL-w*NR)/(v-w)
            assert (NL < at < NR) if strict else (NL <= at <= NR)
            value = YL+v*(at-NL)
            assert value == YR-w*(NR-at)
            bridges.append({'left_block': l['block_id'], 'right_block': r['block_id'], 'gap_lower_N': NL, 'gap_upper_N': NR,
                            'chosen_switch_N': at, 'coordinate_at_switch_mm': value, 'equal_rates_any_switch': v == w,
                            'physical_switch_identified': False})
    return {'rates_mm_cycle': rates, 'blocks': fitted, 'bridges': bridges,
            'source_point_checks': count, 'prediction_stream_sha256': digest.hexdigest()}

def expected_seed(old, lay, blocks):
    items = {b['block_id']: b for b in blocks}
    ranked = {}
    counters = {}
    for g in lay['groups']:
        counters[g['scope']] = counters.get(g['scope'], 0)+1
        ranked[g['variable']] = F(counters[g['scope']])
    origins = {}
    for name in old['records']:
        location = F(0)
        local = [m for m in lay['blocks'] if m['record'] == name]
        for i, m in enumerate(local):
            origins[m['variable']] = location
            if i+1 < len(local):
                next_block = local[i+1]
                last = items[m['block_id']]['points'][-1][1]
                location += ranked[m['rate_variable']]*F(last-m['origin_N'], 1000)
                location += F(next_block['origin_N']-last, 2000)*(ranked[m['rate_variable']]+ranked[next_block['rate_variable']])
    error = F(0)
    for m in lay['blocks']:
        for _, n, y in items[m['block_id']]['points']:
            error = max(error, abs(origins[m['variable']]+ranked[m['rate_variable']]*F(n-m['origin_N'], 1000)-F(y, 10000)))
    return {'E': error, **ranked, **{m['variable']: origins[m['variable']]+error-F(m['first_y_mm']) for m in lay['blocks']}}

def verify(d, p):
    forbidden = {record.HERE/n for n in ['kernel.py', 'study.py']}
    assert all(not getattr(m, '__file__', None) or Path(m.__file__).resolve() not in forbidden for m in list(sys.modules.values()))
    began = time.monotonic()
    assert d['status'] == 'PASS' and d['version'] == record.VERSION and d['parent_pins'] == record.PINS
    assert d['new_floating_optimization'] is False and d['old_optimization_replayed'] is False
    assert all(d[k] == p[k] for k in ['limits', 'timing_class', 'unit_roles'])
    parent = record.parent()
    manifest, blocks, ledger = record.sources(lexical=True)
    ancestor = record.ancestor('audit')
    # Recheck the accepted primal/dual anchor, rather than trust its PASS label.
    with record.old_modules() as old_record:
        ancestor.verify(parent, old_record.load(record.PARENT/'protocol.json'))
    assert d['source_manifest'] == record.pack(manifest) == parent['source_manifest']
    assert d['slot_ledger'] == ledger == parent['slot_ledger']
    assert len(d['cases']) == p['expected_cases'] == 4
    points = bridges = roles = strict_count = 0
    for case, old in zip(d['cases'], parent['cases'], strict=True):
        assert all(case[k] == old[k] for k in ['case_id', 'records', 'sharing'])
        lay = ancestor.layout_for(old, blocks)
        assert record.pack(lay) == old['layout'] and len(lay['variables']) <= p['maximum_variables']
        assert case['infimum_equals_closed_minimum'] is True and case['attained'] is False
        E = F(old['minimum_adjustment_mm'])
        assert F(case['infimum_mm']) == E
        certificate(case['nonattainment_certificate'], old, lay, blocks, ancestor)
        seed = expected_seed(old, lay, blocks)
        assert seed['E'] > E and F(case['strict_seed_allowance_mm']) == seed['E']
        xstar = {n: F(v) for n, v in old['primal_vector'].items()}
        settings = [('closed_optimum', F(0), False), ('midpoint_seed', F(1), True)]
        settings += [('mixture:'+e, F(e), True) for e in p['epsilons']]
        assert len(case['profiles']) == p['profiles_per_case'] == len(settings)
        for q, (label, eps, strict) in zip(case['profiles'], settings, strict=True):
            x = xstar if not strict else {n: (1-eps)*xstar[n]+eps*seed[n] for n in lay['variables']}
            assert q['label'] == label and F(q['epsilon']) == eps and q['strictly_interior'] is strict
            assert q['primal_vector'] == record.pack(x) and F(q['allowance_mm']) == x['E']
            assert F(q['excess_over_infimum_mm']) == eps*(seed['E']-E)
            witness = evaluate(old, lay, blocks, x, strict)
            assert q['witness'] == record.pack(witness)
            points += witness['source_point_checks']
            bridges += len(witness['bridges'])
            roles += len(witness['blocks'])
            strict_count += strict
        assert time.monotonic()-began < p['phase_wall_seconds']
    assert d['density_theorem'] == {'all_positive_epsilon': True, 'open_infimum_equals_closed': True,
                                   'delta_rule': 'epsilon=min(1/2,delta/(Es-E*)) when Es>E*; strict seed otherwise'}
    assert d['screens'] == [{'case_id': c['case_id'], 'allowance_mm': cap, 'compatible': F(cap) > F(c['infimum_mm'])}
                            for c in d['cases'] for cap in p['screens_mm']]
    counts = {'cases': 4, 'source_rows': 16777, 'source_numeric_cells': 100662, 'observed_blocks': 46,
              'planned_slots': 52, 'absent_slots': 6, 'profiles': 28, 'strict_profiles': strict_count,
              'source_point_checks': points, 'bridge_roles': bridges, 'block_roles': roles,
              'nonattainment_certificates': 4, 'equal_infima': 4}
    assert (points, bridges, roles, strict_count) == (352317, 924, 966, 24) and d['counts'] == counts
    return {'status': 'PASS', 'version': record.VERSION, 'study_sha256': record.hashlib.sha256(record.encoded(d)).hexdigest(),
            'counts': counts, 'new_primary_or_optimizer_imported': False, 'RREF_reexecuted': False,
            'old_full_source_anchor_rechecked': True, 'source_constraints_and_signed_optimal_face_proofs_checked': True,
            'all_source_profiles_checked': True, 'search_trace_arithmetic_replayed_by_primary_only': True,
            'physical_validation': False, 'operating_authority': 'none'}

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    target = record.HERE/'results/study.json'
    assert record.sha(target) == args.study_sha256
    result = verify(record.load(target), p)
    out = record.HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(out, result)
    else:
        assert record.sha(out) == args.audit_sha256 and record.load(out) == result
    print(record.encoded(result).decode(), end='')
