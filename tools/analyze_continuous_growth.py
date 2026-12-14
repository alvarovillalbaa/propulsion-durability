"""Complete continuous-growth tables; exact fractions and outward displays."""
import argparse
import csv
from fractions import Fraction as F
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/continuous-growth-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
import record

FREEZE = '62f648cbbb67d4cb6d99ebe6ef816e1d15594e37300b576a4d3006efc881cfc4'
STUDY = 'e3cfd31a53120c40c6686f18cefea9f330aebaed8207552ea0dc4486bcd53a6e'
AUDIT = '27d1c97401a5e906c464194e59c528eb793d31d01ad74c818c4da6438eda4869'
UNITS = record.load(STAGE/'protocol.json')['unit_roles']


def outward(q):
    scale = 10**6
    x = F(q)*scale
    def fixed(n):
        return ('-' if n < 0 else '')+f'{abs(n)//scale}.{abs(n)%scale:06d}'
    return [fixed(x.__floor__()), fixed(x.__ceil__())]


def analyze():
    record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json') == STUDY and record.sha(STAGE/'results/audit.json') == AUDIT
    d = record.load(STAGE/'results/study.json')
    tables = {'sources': d['source_manifest'], 'slots': d['slot_ledger'], 'parents': d['accepted_parent_case_ledger'],
        'cases': [], 'rates': [], 'blocks': [], 'bridges': [], 'duals': [], 'contrasts': d['contrasts'], 'screens': []}
    lineage = {'version': 'ae05/continuous-growth/lineage/1.0.0', 'study_sha256': STUDY, 'unit_roles': UNITS,
        'accepted_parent_reports': record.PINS, 'raw_source_files': [], 'captured_proposals': [], 'prediction_streams': []}
    for s in d['source_manifest']:
        lineage['raw_source_files'].append({'path': str((record.SOURCE/s['record']).relative_to(OWNER)), 'sha256': s['raw_sha256'], 'rows': s['rows']})
    displays = {}
    endpoints = equal_rates = 0
    for c in d['cases']:
        cid = c['case_id']
        display = outward(c['minimum_adjustment_mm'])
        displays[cid] = display
        tables['cases'].append({'case_id': cid, 'sharing': c['sharing'], 'minimum_adjustment_mm': c['minimum_adjustment_mm'],
            'minimum_display_lower': display[0], 'minimum_display_upper': display[1], 'parent_minimum_mm': c['accepted_parent_minimum_mm'],
            'continuity_extra_allowance_mm': c['continuity_extra_allowance_mm'], 'primal_dual_gap': str(F(c['minimum_adjustment_mm'])-F(c['dual_bound_mm'])),
            'source_point_checks': c['witness']['source_point_checks'], 'prediction_stream_sha256': c['witness']['prediction_stream_sha256'],
            'reduced_constraints': c['reduced_constraint_count'], 'physical_material_law_identified': False})
        for g in c['layout']['groups']:
            tables['rates'].append({'case_id': cid, **g, 'internal_rate_mm_per_1000cyc': c['primal_vector'][g['variable']],
                'rate_mm_cycle': c['witness']['rates_mm_cycle'][g['variable']]})
        for key in ['blocks', 'bridges']:
            tables[key] += [{'case_id': cid, **r} for r in c['witness'][key]]
        for b in c['witness']['bridges']:
            endpoints += F(b['chosen_switch_N']) in [F(b['gap_lower_N']), F(b['gap_upper_N'])]
            equal_rates += b['equal_rates_any_switch']
        for r in c['dual_support']:
            tables['duals'].append({'case_id': cid, 'row_id': r['row_id'], 'kind': r['kind'], 'weight': r['weight'], 'bound': r['bound'],
                'coefficients_json': record.encoded(r['coefficients']).decode().strip(), 'reference_json': record.encoded({k: v for k, v in r.items() if k not in ['coefficients', 'bound', 'weight']}).decode().strip()})
        tables['screens'] += [{'case_id': cid, **r} for r in c['screens']]
        lineage['prediction_streams'].append({'case_id': cid, 'source_point_checks': c['witness']['source_point_checks'], 'sha256': c['witness']['prediction_stream_sha256'],
            'tape_carried': False, 'all_reconstruction_inputs_carried_or_source_pinned': True})
        binding = c['proposal_binding']
        if 'selection_path' in binding:
            selection = record.load(STAGE/binding['selection_path'])
            lineage['captured_proposals'].append({'case_id': cid, **binding, 'attempts': selection['attempts']})
    raw = {}
    for name, rows in tables.items():
        f = io.StringIO(newline='')
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        raw['continuous-growth-'+name+'.csv'] = f.getvalue().encode()
    summary = {'status': 'PASS', 'freeze_sha256': FREEZE, 'study_sha256': STUDY, 'audit_sha256': AUDIT, 'counts': d['counts'],
        'minimum_displays_mm': displays, 'pooled_rate_sharing_extra_display_mm': outward(d['contrasts'][-1]['extra_allowance_mm']),
        'closed_gap_endpoint_witnesses': endpoints, 'equal_rate_switches_not_identified': equal_rates,
        'physical_validation': False, 'old_integer_duration_timing_constraints_imposed': False, 'floating_discovery_replayed': False,
        'CSV_sha256': {n: record.hashlib.sha256(v).hexdigest() for n, v in raw.items()},
        'CSV_rows': {'continuous-growth-'+n+'.csv': len(v) for n, v in tables.items()},
        'CSV_cells': sum(len(v)*len(v[0]) for v in tables.values()), 'lineage_sha256': record.hashlib.sha256(record.encoded(lineage)).hexdigest()}
    return summary, tables, raw, lineage


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    summary, _, raw, lineage = analyze()
    for name, obj in [('continuous-growth-analysis.json', summary), ('continuous-growth-lineage.json', lineage)]:
        if a.check:
            assert (OUT/name).read_bytes() == record.encoded(obj)
        else:
            record.write(OUT/name, obj)
    for name, body in raw.items():
        if a.check:
            assert (OUT/name).read_bytes() == body
        else:
            with (OUT/name).open('xb') as f:
                f.write(body)
    print({'status': 'PASS', 'counts': summary['counts'], 'CSV_rows': summary['CSV_rows'], 'CSV_cells': summary['CSV_cells']})
