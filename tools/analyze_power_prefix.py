"""Complete matched-cutoff tables, including the candidate's negative outcome."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import io
from pathlib import Path
import sys
OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/surface-power-prefix-v1'
OUT = OWNER / 'docs/results/2026/11-19'
sys.path.insert(0, str(STAGE))
import records
FREEZE = 'e634fdd48ae2aa0c4930b364c6350bc26beb3d8f5f6b0388cb7c387ab3ff4145'
STUDY = '147980104439cca467bfaee962a6d1185f8dacac649fcfc979c40c84b859eaa7'
AUDIT = '0cab08317e03cbc94975fc0244fd1bb64d3ad18e56f94b49f1ed92555a51566f'


def outward(value, places=6):
    q = Q(value)
    scale = 10 ** places
    a = q.numerator * scale // q.denominator
    b = -((-q.numerator * scale) // q.denominator)
    def show(n):
        return ('-' if n < 0 else '') + str(abs(n) // scale) + '.' + str(abs(n) % scale).zfill(places)
    return show(a), show(b)


def analyze():
    records.checked(FREEZE)
    assert records.sha(STAGE / 'results/study.json') == STUDY and records.sha(STAGE / 'results/audit.json') == AUDIT
    s = records.load(STAGE / 'results/study.json')
    parent = {r['record_id']: r for r in records.parent_rows()}
    features, cases, metrics, pairs, pair_summaries = [], [], [], [], []
    for f in s['features']:
        row = parent[f['record_id']]
        missing = ','.join(key + '=' + row['source_fields'][key]['status'] for key in ['N_at_0.1mm', 'N_at_0.2mm', 'N_at_0.5mm'] if row['source_fields'][key]['status'] != 'REPORTED_VALUE')
        payload, fitted = f['payload'], f['fitted_surface_power']
        ns = [''] * 3 if payload is None else [e['cycles_exact'] for e in payload['events']]
        features.append({'record_id': f['record_id'], 'prefix_available': payload is not None, 'N_0.1mm': ns[0], 'N_0.2mm': ns[1],
                         'N_0.5mm_cutoff': ns[2], 'missing_prefix_fields': missing, 'anonymous_payload_sha256': f['payload_sha256'],
                         'timing_ratio_exact': '' if fitted is None else fitted['timing_ratio_exact'],
                         'surface_exponent_lower_exact': '' if fitted is None else fitted['surface_power_exponent_interval'][0],
                         'surface_exponent_upper_exact': '' if fitted is None else fitted['surface_power_exponent_interval'][1]})
    for c in s['cases']:
        p, e = c['prediction'], c['evaluation']
        def bound(obj, key, i):
            return '' if obj is None or obj.get(key) is None else obj[key][i]
        cases.append({'record_id': c['record_id'], 'arm': c['arm'], 'target_surface_mm': c['target_surface_c_mm_exact'],
                      'cutoff_cycles': '' if p is None else p['cutoff_cycles_exact'],
                      'elapsed_lower_exact': bound(p, 'elapsed_cycles', 0), 'elapsed_upper_exact': bound(p, 'elapsed_cycles', 1),
                      'reach_lower_exact': bound(p, 'reach_cycles', 0), 'reach_upper_exact': bound(p, 'reach_cycles', 1),
                      'source_outcome_status': c['source_outcome_status'], 'evaluation_status': e['status'],
                      'observed_remaining_cycles': e['observed_elapsed_cycles_exact'],
                      'remaining_error_lower_exact': bound(e, 'elapsed_relative_absolute_error', 0),
                      'remaining_error_upper_exact': bound(e, 'elapsed_relative_absolute_error', 1),
                      'total_error_lower_exact': bound(e, 'total_relative_absolute_error', 0),
                      'total_error_upper_exact': bound(e, 'total_relative_absolute_error', 1),
                      'remaining_diagnostic': e['elapsed_diagnostic'], 'total_diagnostic': e['total_diagnostic'], 'fracture_order': e['fracture_order']})
    for arm, summary in s['summaries'].items():
        mean = list(map(Q, summary['mean_elapsed_relative_absolute_error']))
        total = list(map(Q, summary['mean_total_relative_absolute_error']))
        metrics.append({'arm': arm, 'scheduled': summary['scheduled'], 'scorable': summary['status_counts']['OBSERVED_REACH_SCORED'],
                        'remaining_within_10percent': summary['elapsed_diagnostics'].get('WITHIN_10_PERCENT', 0),
                        'remaining_outside_10percent': summary['elapsed_diagnostics'].get('OUTSIDE_10_PERCENT', 0),
                        'total_within_10percent': summary['total_diagnostics'].get('WITHIN_10_PERCENT', 0),
                        'total_pass_remaining_fail': summary['total_within_but_elapsed_outside'],
                        'mean_remaining_error_percent_lower': outward(100 * mean[0])[0],
                        'mean_remaining_error_percent_upper': outward(100 * mean[1])[1],
                        'mean_total_error_percent_lower': outward(100 * total[0])[0],
                        'mean_total_error_percent_upper': outward(100 * total[1])[1]})
    lookup = {(c['record_id'], c['arm'], c['target_surface_c_mm_exact']): c for c in s['cases']}
    for baseline in ['last_interval_linear', 'last_interval_log']:
        selected = []
        for f in s['features']:
            for target in ['1', '5/2']:
                a = lookup[f['record_id'], 'three_event_power', target]['evaluation']
                b = lookup[f['record_id'], baseline, target]['evaluation']
                assert a['status'] == b['status']
                result = {'record_id': f['record_id'], 'target_surface_mm': target, 'baseline': baseline, 'status': a['status'],
                          'candidate_error_lower_exact': '', 'candidate_error_upper_exact': '', 'baseline_error_lower_exact': '',
                          'baseline_error_upper_exact': '', 'difference_lower_exact': '', 'difference_upper_exact': '', 'relation': 'NOT_SCORED'}
                if a['status'] == 'OBSERVED_REACH_SCORED':
                    al, ah = map(Q, a['elapsed_relative_absolute_error'])
                    bl, bh = map(Q, b['elapsed_relative_absolute_error'])
                    relation = 'CANDIDATE_SMALLER_ERROR' if ah < bl else 'BASELINE_SMALLER_ERROR' if al > bh else 'SAME_EXACT_ERROR' if al == ah == bl == bh else 'ARITHMETIC_ORDER_UNRESOLVED'
                    result.update(candidate_error_lower_exact=str(al), candidate_error_upper_exact=str(ah), baseline_error_lower_exact=str(bl),
                                  baseline_error_upper_exact=str(bh), difference_lower_exact=str(al - bh), difference_upper_exact=str(ah - bl), relation=relation)
                selected.append(result)
        scored = [r for r in selected if r['status'] == 'OBSERVED_REACH_SCORED']
        mean = [sum((Q(r[key]) for r in scored), Q(0)) / len(scored) for key in ['difference_lower_exact', 'difference_upper_exact']]
        pair_summaries.append({'baseline': baseline, 'scheduled_pairs': len(selected), 'scored_pairs': len(scored),
                               'relations': dict(Counter(r['relation'] for r in scored)),
                               'mean_candidate_minus_baseline_error_percent': [outward(100 * mean[0])[0], outward(100 * mean[1])[1]]})
        pairs.extend(selected)
    tables = {'power-prefix-features.csv': features, 'power-prefix-cases.csv': cases, 'power-prefix-metrics.csv': metrics, 'power-prefix-pairs.csv': pairs}
    payloads = {}
    for name, rows in tables.items():
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        payloads[name] = stream.getvalue().encode()
    analysis = {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': FREEZE, 'study_sha256': STUDY, 'audit_sha256': AUDIT,
                'counts': s['counts'], 'metrics': metrics, 'pair_summaries': pair_summaries, 'CSV_rows': {n: len(r) for n, r in tables.items()},
                'missing_prefixes': [r for r in features if not r['prefix_available']],
                'matched_cutoff_surface_mm': '1/2', 'older_cutoff_results_not_a_matched_comparator': True,
                'material_growth_law_identified': False, 'independent_source_transcription_review': False, 'physical_uncertainty_bounds': False}
    return analysis, tables, payloads


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    obj, tables, raw = analyze()
    raw['power-prefix-analysis.json'] = records.encoded(obj)
    for name, data in raw.items():
        if args.check:
            assert (OUT / name).read_bytes() == data
        else:
            with (OUT / name).open('xb') as f:
                f.write(data)
    print({'status': 'PASS', 'CSV_rows': sum(map(len, tables.values())), 'pair_summaries': obj['pair_summaries']})
