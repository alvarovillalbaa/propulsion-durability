"""Exact profile,bridge and optimal-face tables, with bounded outward displays."""
import argparse
import csv
from fractions import Fraction as F
import io
from pathlib import Path
import sys
OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/open-gap-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
import record
UNITS = {'coordinate': 'mm', 'allowance': 'mm', 'cycle': 'cycle', 'rate': 'mm/cycle', 'epsilon': '1', 'nominal_gamma': '1'}

def outward(value):
    x = F(value)*10**6
    def fixed(n):
        return ('-' if n < 0 else '')+f'{abs(n)//10**6}.{abs(n)%10**6:06d}'
    return [fixed(x.__floor__()), fixed(x.__ceil__())]

def pins():
    result = record.load(OUT/'open-gap-pins.json')
    assert set(result) == {'freeze.json', 'results/study.json', 'results/audit.json'}
    for n, h in result.items():
        assert record.sha(STAGE/n) == h
    record.checked(result['freeze.json'])
    return result

def analyze():
    scientific = pins()
    d = record.load(STAGE/'results/study.json')
    tables = {'cases': [], 'profiles': [], 'blocks': [], 'bridges': [], 'certificates': [], 'proof_terms': [], 'screens': d['screens']}
    lineage = {'version': 'ae05/open-gap/lineage/1.0.0', 'scientific_pins': scientific, 'accepted_parent_pins': record.PINS,
               'raw_source_files': [{'path': 'successors/delamination-block-v1/source/'+s['record'], 'sha256': s['raw_sha256'], 'rows': s['rows']} for s in d['source_manifest']],
               'prediction_streams': [], 'unit_roles': d['unit_roles']}
    displays = {}
    for case in d['cases']:
        cid = case['case_id']
        proof = case['nonattainment_certificate']
        displays[cid] = outward(case['infimum_mm'])
        tables['cases'].append({'case_id': cid, 'sharing': case['sharing'], 'infimum_mm': case['infimum_mm'],
                                'infimum_display_lower': displays[cid][0], 'infimum_display_upper': displays[cid][1],
                                'attained': case['attained'], 'strict_seed_allowance_mm': case['strict_seed_allowance_mm'],
                                'opposite_slack_lower_bound_mm': proof['opposite_slack_lower_bound_mm'], 'physical_validation': False})
        tables['certificates'].append({'case_id': cid, 'forced_tight_edge': proof['forced_tight_edge'], 'opposite_row': proof['opposite']['row_id'],
                                       'opposite_slack_lower_bound_mm': proof['opposite_slack_lower_bound_mm'], 'all_closed_optima': True})
        for kind, values in [('equality', proof['equality_weights']), ('nonnegative_variable', proof['nonnegative_variable_weights'])]:
            tables['proof_terms'] += [{'case_id': cid, 'kind': kind, 'term': n, 'weight': v} for n, v in values.items()]
        for q in case['profiles']:
            tape = q['witness']
            tables['profiles'].append({'case_id': cid, 'profile': q['label'], 'epsilon': q['epsilon'],
                                       'strictly_interior': q['strictly_interior'], 'allowance_mm': q['allowance_mm'],
                                       'excess_over_infimum_mm': q['excess_over_infimum_mm'],
                                       'source_point_checks': tape['source_point_checks'], 'prediction_stream_sha256': tape['prediction_stream_sha256']})
            for name in ['blocks', 'bridges']:
                tables[name] += [{'case_id': cid, 'profile': q['label'], **r} for r in tape[name]]
            lineage['prediction_streams'].append({'case_id': cid, 'profile': q['label'], 'sha256': tape['prediction_stream_sha256'],
                                                   'source_point_checks': tape['source_point_checks'], 'tape_carried': False})
    raw = {}
    for name, rows in tables.items():
        stream = io.StringIO(newline='')
        w = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
        raw['open-gap-'+name+'.csv'] = stream.getvalue().encode()
    analysis = {'status': 'PASS', 'scientific_pins': scientific, 'counts': d['counts'], 'infimum_displays_mm': displays,
                'all_four_open_infima_equal_closed_minima': True, 'all_four_infima_not_attained': True,
                'arbitrary_positive_accuracy_theorem': True, 'finite_epsilon_grid_is_illustration_only': True,
                'physical_validation': False, 'new_optimizer': False,
                'CSV_sha256': {n: record.hashlib.sha256(body).hexdigest() for n, body in raw.items()},
                'CSV_rows': {'open-gap-'+n+'.csv': len(rows) for n, rows in tables.items()},
                'CSV_cells': sum(len(rows)*len(rows[0]) for rows in tables.values()),
                'lineage_sha256': record.hashlib.sha256(record.encoded(lineage)).hexdigest()}
    return analysis, raw, lineage

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    summary, payloads, lineage = analyze()
    for n, value in [('open-gap-analysis.json', summary), ('open-gap-lineage.json', lineage)]:
        if args.check:
            assert (OUT/n).read_bytes() == record.encoded(value)
        else:
            record.write(OUT/n, value)
    for n, body in payloads.items():
        if args.check:
            assert (OUT/n).read_bytes() == body
        else:
            with (OUT/n).open('xb') as f:
                f.write(body)
    print(record.encoded({'status': 'PASS', 'CSV_rows': summary['CSV_rows'], 'CSV_cells': summary['CSV_cells']}).decode(), end='')
