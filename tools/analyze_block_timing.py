"""Exact tables for all frozen timing/occupancy and nominal-load roles."""
import argparse
import csv
from fractions import Fraction as F
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/block-timing-v1'
OUT = OWNER / 'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
import record

FREEZE = '57330346c76d95e149d386072b56bc2a8d19115f611490dc8dcaa213e6d0c6dc'
STUDY = '1dd602d1006944ce58c1d9d8f7d6a401a94c9c5624213408ac7dfdee055ca720'
AUDIT = 'b1ee4f0d3565cdf73fc5630f190f3c26a938e3e3bc698019504275f85a22da48'


def outward(x):
    q = F(x) * 1000000
    lo, hi = q.numerator // q.denominator, -(-q.numerator // q.denominator)
    return [f'{n // 1000000}.{n % 1000000:06d}' for n in [lo, hi]]


def analyze():
    record.checked(FREEZE)
    assert record.sha(STAGE / 'results/study.json') == STUDY and record.sha(STAGE / 'results/audit.json') == AUDIT
    d, audit = record.load(STAGE / 'results/study.json'), record.load(STAGE / 'results/audit.json')
    tables = {k: [] for k in ['records', 'switches', 'occupancy', 'slots', 'queries', 'states', 'functionals']}
    summaries = []
    for r, a in zip(d['records'], audit['records'], strict=True):
        name = r['record']
        delta = r['minimum_internal_duration_deviation_cycles']
        first, last = r['observed_window_open_closed']
        critical = a['critical_pair']
        summaries.append({'record': name, 'minimum_internal_duration_deviation_cycles': delta,
            'observed_window_cycles': last - first, 'critical_pair': critical,
            'free_functional_bounds': a['free_weighted_gamma_cycles_bounds'],
            'minimum_budget_functional_bounds': a['minimum_budget_weighted_gamma_cycles_bounds'],
            'free_mean_gamma_outward': [outward(F(a['free_weighted_gamma_cycles_bounds'][0]) / (last - first))[0], outward(F(a['free_weighted_gamma_cycles_bounds'][1]) / (last - first))[1]],
            'minimum_budget_mean_gamma_outward': [outward(F(a['minimum_budget_weighted_gamma_cycles_bounds'][0]) / (last - first))[0], outward(F(a['minimum_budget_weighted_gamma_cycles_bounds'][1]) / (last - first))[1]]})
        tables['records'].append({'record': name, 'rows': r['rows'], 'first_N': first, 'last_N': last,
            'observed_window_cycles': last - first, 'observed_blocks': r['observed_blocks'], 'internal_duration_roles': len(r['internal_nominal_durations']),
            'minimum_internal_duration_deviation_cycles': delta, 'critical_after_block_i': critical[0] + 1,
            'critical_after_block_j': critical[1] + 1, 'critical_difference_cycles': critical[2], 'critical_distance': critical[3],
            'unknown_full_outer_durations': 2, 'physical_delay_identified': False})
        for raw, q in zip(r['switch_boxes'], r['sharp_boundary_marginals'], strict=True):
            tables['switches'].append({'record': name, **raw, 'minimum_budget_lower_N': q['lower_N'], 'minimum_budget_upper_N': q['upper_N']})
        for q in r['sharp_observed_window_occupancy']:
            lo, hi = q['observed_window_cycles_bounds']
            nominal = q['nominal_full_duration']
            partial = q['partial_observed_window']
            tables['occupancy'].append({'record': name, 'block': q['block'], 'partial_observed_window': partial,
                'nominal_full_duration_cycles': nominal, 'minimum_window_cycles': lo, 'maximum_window_cycles': hi,
                'minimum_full_duration_departure_cycles': None if partial else lo - nominal,
                'maximum_full_duration_departure_cycles': None if partial else hi - nominal,
                'full_internal_duration_relation': 'OUTER_PARTIAL_NOT_COMPARED' if partial else ('FORCED_SHORTER' if hi < nominal else 'FORCED_LONGER' if lo > nominal else 'NOMINAL_PERMITTED')})
        tables['slots'] += [{'record': name, **q} for q in r['plan_slots']]
        tables['queries'] += [{'record': name, 'delta_cycles': q['delta_cycles'], 'feasible': q['feasible'],
            'failed_switch_index': q.get('failed_at'), 'forward_intervals': len(q['forward'])} for q in r['feasibility_queries']]
        for j, layer in enumerate(r['minimum_budget_functional']['layers']):
            tables['states'] += [dict(zip(['record', 'after_block', 'N', 'min_prefix_cost_int', 'max_prefix_cost_int', 'min_parent_N', 'max_parent_N'], [name, j + 1, *v])) for v in layer]
        for domain, extrema in [('ALL_LABEL_BOXES', r['free_label_box_extrema']), ('MINIMUM_DURATION_BUDGET', r['minimum_budget_functional']['extrema'])]:
            lo, hi = [F(q['weighted_gamma_cycles']) for q in extrema]
            tables['functionals'].append({'record': name, 'domain': domain, 'minimum_weighted_gamma_cycles': str(lo),
                'maximum_weighted_gamma_cycles': str(hi), 'width_weighted_gamma_cycles': str(hi - lo),
                'minimum_mean_gamma': str(lo / (last - first)), 'maximum_mean_gamma': str(hi / (last - first)),
                'minimum_mean_gamma_outward': outward(lo / (last - first))[0], 'maximum_mean_gamma_outward': outward(hi / (last - first))[1]})
    raw_tables = {}
    for label, rows in tables.items():
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        raw_tables['block-timing-' + label + '.csv'] = stream.getvalue().encode()
    summary = {'status': 'PASS', 'freeze_sha256': FREEZE, 'study_sha256': STUDY, 'audit_sha256': AUDIT,
        'counts': audit['counts'], 'record_cards': summaries,
        'forced_internal_shorter_roles': sum(x['full_internal_duration_relation'] == 'FORCED_SHORTER' for x in tables['occupancy']),
        'forced_internal_longer_roles': sum(x['full_internal_duration_relation'] == 'FORCED_LONGER' for x in tables['occupancy']),
        'CSV_sha256': {n: record.hashlib.sha256(b).hexdigest() for n, b in raw_tables.items()},
        'CSV_rows': {'block-timing-' + k + '.csv': len(v) for k, v in tables.items()},
        'CSV_cells': sum(len(v) * len(v[0]) for v in tables.values()),
        'functional_is_actual_energy_or_damage': False, 'physical_delay_inferred': False}
    return summary, tables, raw_tables


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    summary, _, raw = analyze()
    path = OUT / 'block-timing-analysis.json'
    if a.check:
        assert path.read_bytes() == record.encoded(summary)
        for name, body in raw.items():
            assert (OUT / name).read_bytes() == body
    else:
        for name, body in raw.items():
            with (OUT / name).open('xb') as f:
                f.write(body)
        record.write(path, summary)
    print(summary)
