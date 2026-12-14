"""Complete conditional rate-law tables with outward display intervals."""
import argparse
import csv
from fractions import Fraction as F
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/load-rate-law-v1'
OUT = OWNER / 'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
import record

FREEZE = 'c6dfdf2d74f724e0696a0bbabac37800e2a48179b03e72325e9a252891ed27d6'
STUDY = '3b6b1ac2629990729ccb6c1460e18ea3f7bd3fbf1e5a1d53c2aa4f6138234a4d'
AUDIT = '53c7798e8e8c1ed6094a0a6fbead97a13e0f4ba649c8b4b960f400dc78350065'


def outward(q):
    x = F(q) * 10**6
    return [f'{v // 10**6}.{v % 10**6:06d}' for v in [x.__floor__(), x.__ceil__()]]


def reference(ref):
    return None if ref is None else ':'.join(str(ref[k]) for k in ['group_id', 'block_id', 'first_row', 'last_row'])


def analyze():
    record.checked(FREEZE)
    assert record.sha(STAGE / 'results/study.json') == STUDY and record.sha(STAGE / 'results/audit.json') == AUDIT
    d = record.load(STAGE / 'results/study.json')
    tables = {'slots': d['slot_ledger'], 'hulls': [], 'cases': [], 'rates': [], 'witnesses': [], 'screens': [], 'contrasts': []}
    for block_id, vertices in d['block_hulls'].items():
        for j, i in enumerate(vertices):
            tables['hulls'].append({'block_id': block_id, 'vertex_order': j, 'source_row': i})
    cards = []
    for c in d['cases']:
        left, right = outward(c['minimum_adjustment_mm'])
        bound = c['critical_lower_bound']
        tables['cases'].append({k: c[k] for k in ['case_id', 'scope', 'family', 'sharing', 'ordering', 'minimum_adjustment_mm', 'source_row_roles']} | {
            'observed_blocks': len(c['block_ids']), 'rate_groups': len(c['groups']), 'minimum_allowance_mm_display_lower': left,
            'minimum_allowance_mm_display_upper': right, 'dual_kind': bound['kind'],
            'dual_lower_pair': reference(bound['lower_source']), 'dual_upper_pair': reference(bound['upper_source']),
            'physical_material_law_identified': False, 'continuity_between_blocks_enforced': False})
        if c['scope'] == 'pooled' or c['scope'] in record.NAMES:
            cards.append({'case_id': c['case_id'], 'minimum_adjustment_mm': c['minimum_adjustment_mm'], 'outward_display_mm': [left, right]})
        groups = {g['group_id']: g for g in c['groups']}
        for r in c['rate_marginals']:
            g = groups[r['group_id']]
            tables['rates'].append({'case_id': c['case_id'], 'group_id': r['group_id'], 'nominal_gamma': g['gamma'],
                'blocks': ','.join(g['block_ids']), 'records': ','.join(g['records']),
                'minimum_rate_mm_cycle': r['minimum_rate_mm_cycle'], 'maximum_rate_mm_cycle': r['maximum_rate_mm_cycle'],
                'minimum_support': reference(r['minimum_support']), 'maximum_support': reference(r['maximum_support']),
                'calibrated_uncertainty': False, 'independent_parameter_box': False})
        for w in c['witnesses']:
            for b in w['blocks']:
                tables['witnesses'].append({'case_id': c['case_id'], 'witness': w['kind'], 'block_id': b['block_id'],
                    'group_id': b['group_id'], 'rate_mm_cycle': w['rates_mm_cycle'][b['group_id']], 'origin_N': b['origin_N'],
                    'intercept_mm': b['intercept_mm'], 'intercept_lower_mm': b['intercept_interval_mm'][0], 'intercept_upper_mm': b['intercept_interval_mm'][1],
                    'maximum_residual_mm': b['maximum_residual_mm'], 'worst_source_row': b['worst_source_row'], 'source_points': b['source_points']})
        for s in c['screens']:
            tables['screens'].append({'case_id': c['case_id'], **s, 'minimum_adjustment_mm': c['minimum_adjustment_mm']})
    for c in d['contrasts']:
        tables['contrasts'].append({**c, 'extra_mm_display_lower': outward(c['extra_adjustment_mm'])[0], 'extra_mm_display_upper': outward(c['extra_adjustment_mm'])[1]})
    raw = {}
    for label, rows in tables.items():
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        raw['load-rate-law-' + label + '.csv'] = stream.getvalue().encode()
    summary = {'status': 'PASS', 'freeze_sha256': FREEZE, 'study_sha256': STUDY, 'audit_sha256': AUDIT,
        'counts': d['counts'], 'record_and_pooled_cases': cards, 'contrasts': d['contrasts'],
        'CSV_sha256': {n: record.hashlib.sha256(body).hexdigest() for n, body in raw.items()},
        'CSV_rows': {'load-rate-law-' + n + '.csv': len(v) for n, v in tables.items()},
        'CSV_cells': sum(len(v) * len(v[0]) for v in tables.values()), 'physical_material_law_identified': False,
        'physical_load_history_effect_identified': False, 'calibrated_coordinate_or_rate_error': False}
    return summary, tables, raw


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    summary, _, raw = analyze()
    path = OUT / 'load-rate-law-analysis.json'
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
