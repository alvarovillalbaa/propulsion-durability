"""Complete exposed-source constant-rate family comparison and exact replay."""
import argparse
import json
import time
import kernel
import record
import sources


def execute(p):
    began = time.monotonic()
    manifests, blocks, ledger = sources.cohort()
    vertices = {b['block_id']: kernel.hull(b['points']) for b in blocks}
    pair_cache = {b['block_id']: kernel.constraints(b, vertices[b['block_id']]) for b in blocks}
    pair_count = sum(len(p) for p in pair_cache.values())
    assert pair_count <= p['resources']['maximum_hull_pair_constraints']
    by_id = {b['block_id']: b for b in blocks}
    cases = []
    for spec in sources.specifications(blocks):
        case = kernel.analyze(spec, [by_id[b] for b in spec['block_ids']], pair_cache, p['screens_mm'])
        cases.append(case)
        assert time.monotonic() - began < p['resources']['phase_wall_seconds']
        print(json.dumps({'case': case['case_id'], 'completed': len(cases)}), flush=True)
    by_case = {c['case_id']: c for c in cases}
    contrasts = []
    for first, last in sources.comparisons():
        gap = by_case[last]['minimum_adjustment_mm'] - by_case[first]['minimum_adjustment_mm']
        assert gap >= 0
        contrasts.append({'relaxed_case': first, 'restricted_case': last, 'extra_adjustment_mm': gap, 'strict_increase': gap > 0})
    counts = {'records': len(manifests), 'source_rows': sum(m['rows'] for m in manifests), 'source_numeric_cells': sum(m['numeric_cells'] for m in manifests),
        'observed_blocks': len(blocks), 'planned_slots': len(ledger), 'absent_slots': sum(l['status'] == 'NOT_OBSERVED' for l in ledger),
        'cases': len(cases), 'case_source_row_roles': sum(c['source_row_roles'] for c in cases),
        'witness_source_checks': 2 * sum(c['source_row_roles'] for c in cases),
        'hull_vertex_roles': sum(map(len, vertices.values())), 'hull_pair_constraints': pair_count,
        'rate_marginals': sum(len(c['rate_marginals']) for c in cases), 'dual_certificates': len(cases),
        'positive_adjustment_cases': sum(c['minimum_adjustment_mm'] > 0 for c in cases), 'screens': sum(len(c['screens']) for c in cases),
        'compatible_screens': sum(s['compatible'] for c in cases for s in c['screens']),
        'excluded_screens': sum(not s['compatible'] for c in cases for s in c['screens']),
        'nested_contrasts': len(contrasts), 'strict_extra_allowance_contrasts': sum(c['strict_increase'] for c in contrasts)}
    assert (counts['records'], counts['source_rows'], counts['source_numeric_cells'], counts['observed_blocks'], counts['planned_slots'],
        counts['absent_slots'], counts['cases'], counts['case_source_row_roles'], counts['witness_source_checks'], counts['screens'], len(contrasts)) == (2, 16777, 100662, 46, 52, 6, 57, 150993, 301986, 285, 9)
    return {'status': 'PASS', 'version': record.VERSION, 'source_manifest': manifests, 'plan_sha256': record.sha(record.PLAN),
        'slot_ledger': ledger, 'block_hulls': vertices, 'cases': cases, 'contrasts': contrasts, 'counts': counts,
        'limits': p['limits'], 'optimizer_uses_floating_search': False, 'old_parent_outcomes_recomputed': False}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    a = cli.parse_args()
    p = record.checked(a.freeze_sha256)
    path = record.HERE / 'results/study.json'
    if a.mode == 'capture':
        record.write(record.HERE / 'results/first-study-attempt.json', {'freeze_sha256': a.freeze_sha256, 'preserve_on_failure': True})
    else:
        assert record.sha(path) == a.study_sha256
    d = execute(p)
    if a.mode == 'capture':
        record.write(path, d)
    else:
        assert path.read_bytes() == record.encoded(d), 'exact study replay'
    print(json.dumps({'status': 'PASS', 'study_sha256': record.sha(path), 'counts': d['counts']}))
