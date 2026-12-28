"""Exact presentation of frozen source reconciliation; no new model fitting."""
import argparse
import csv
from fractions import Fraction as F
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/delamination-methods-v1'
OUT = OWNER / 'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
import record

FREEZE = '711e8cd66859e1445cd04965472901f67dc7fd8ed03040006375448b86130f67'
STUDY = '919971eda0a97b31b3328bd9fb9c49eb64fca5bb5cff787b9fd8e280cc25d770'
AUDIT = '4f9b3014a77581c79e4293cfc7511f74d594c49411fbd52a39ec41029c009de5'


def analyze():
    record.checked(FREEZE)
    assert record.sha(STAGE / 'results/study.json') == STUDY and record.sha(STAGE / 'results/audit.json') == AUDIT
    d, audit = record.load(STAGE / 'results/study.json'), record.load(STAGE / 'results/audit.json')
    tables = {k: [] for k in ['blocks', 'records', 'scopes', 'transitions', 'outside']}
    conflicts = []
    for r in d['records']:
        observed = [s for s in r['slots'] if s['observations']]
        lower = max(s['last_source_N'] - s['planned_end_inclusive'] for s in observed)
        upper = min(s['first_source_N'] - s['planned_start_exclusive'] - 1 for s in observed)
        lo = next(s for s in observed if s['last_source_N'] - s['planned_end_inclusive'] == lower)
        hi = next(s for s in observed if s['first_source_N'] - s['planned_start_exclusive'] - 1 == upper)
        conflicts.append({'record': r['record'], 'required_d_lower': lower, 'required_d_upper': upper,
            'lower_witness_block': lo['block'], 'lower_witness_N': lo['last_source_N'],
            'upper_witness_block': hi['block'], 'upper_witness_N': hi['first_source_N'],
            'integer_offset_feasible': lower <= upper})
        tables['records'].append({**conflicts[-1], 'rows': r['rows'], 'first_N': r['first_N'], 'last_N': r['last_N'],
            'observed_blocks': len(observed), 'absent_blocks': ';'.join(str(s['block']) for s in r['slots'] if not s['observations']),
            'outside_rows': sum(s['zero_offset_outside_rows'] for s in observed),
            'missing_nominal_grid_points': sum(s['missing_nominal_grid_points'] for s in r['slots']),
            'whole_minimum_allowance_mm': r['scopes'][0]['minimum_allowance_mm']})
        for s in r['slots']:
            tables['blocks'].append({**{k: v for k, v in s.items() if k != 'nominal_energy_cards'},
                'Gmax_at_Gc1359_J_m2': s['nominal_energy_cards'][0]['Gmax_J_m2'],
                'Gmin_at_Gc1359_J_m2': s['nominal_energy_cards'][0]['Gmin_J_m2'],
                'Gmax_at_Gc1360_J_m2': s['nominal_energy_cards'][1]['Gmax_J_m2'],
                'Gmin_at_Gc1360_J_m2': s['nominal_energy_cards'][1]['Gmin_J_m2']})
        for q in r['scopes']:
            pair = q['critical_pair_indices']
            tables['scopes'].append({'scope': q['scope'], 'rows': q['rows'], 'minimum_allowance_mm': q['minimum_allowance_mm'],
                'critical_i': None if pair is None else pair[0], 'critical_j': None if pair is None else pair[1],
                **{'feasible_at_' + x['allowance_mm'] + '_mm': x['feasible'] for x in q['allowance_screens']}})
        tables['transitions'] += [{'record': r['record'], **t} for t in r['transitions']]
        raw = (OWNER / 'successors/delamination-block-v1/source' / r['record']).read_text().splitlines()
        for index, line in enumerate(raw[1:]):
            if not line.strip():
                continue
            tokens = line.split()
            n, b = int(tokens[0]), int(tokens[2])
            s = r['slots'][b - 1]
            if not s['planned_start_exclusive'] < n <= s['planned_end_inclusive']:
                tables['outside'].append({'record': r['record'], 'source_zero_based_row': index, 'block': b, 'N': n,
                    'nominal_start_exclusive': s['planned_start_exclusive'], 'nominal_end_inclusive': s['planned_end_inclusive'],
                    'outside_by_cycles': s['planned_start_exclusive'] + 1 - n if n <= s['planned_start_exclusive'] else n - s['planned_end_inclusive']})
    raw_tables = {}
    for label, rows in tables.items():
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        raw_tables['delamination-methods-' + label + '.csv'] = stream.getvalue().encode()
    summary = {'status': 'PASS', 'freeze_sha256': FREEZE, 'study_sha256': STUDY, 'audit_sha256': AUDIT,
        'counts': audit['counts'], 'clock_conflicts': conflicts,
        'CSV_sha256': {n: record.hashlib.sha256(b).hexdigest() for n, b in raw_tables.items()},
        'CSV_rows': {'delamination-methods-' + k + '.csv': len(v) for k, v in tables.items()},
        'CSV_cells': sum(len(v) * len(v[0]) for v in tables.values()),
        'physical_error_bound_inferred': False, 'nominal_grid_missing_is_camera_failure': False,
        'two_printed_Gc_values_are_uncertainty_endpoints': False}
    return summary, tables, raw_tables


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    summary, _, raw = analyze()
    path = OUT / 'delamination-methods-analysis.json'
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
