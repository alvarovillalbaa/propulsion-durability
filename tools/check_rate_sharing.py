"""Verify exact rate-sharing frontiers and derived FND-01 evidence."""
import argparse
from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
OUT = OWNER/'docs/results/2026/11-24'
STAGE = OWNER/'successors/rate-sharing-v1.0.2'
PREFIX = 'rate-sharing-'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import bundle
from bundle import record
from research_contracts import validate, verify_payloads

UNITS = {'coordinate_allowance': 'mm', 'rate_gap': 'mm/(1000 cycle)', 'reported_clock': 'cycle', 'switch_margin': '1'}
PARENT = OUT/'switch-margin-study.artifact.json'


def allowance_at(frontier, gap):
    points = [(Q(v['rate_gap_mm_per_1000']), Q(v['coordinate_allowance_mm'])) for v in frontier]
    for (a, ea), (b, eb) in zip(points, points[1:]):
        if gap <= b:
            assert a <= gap and a < b
            return ((b-gap)*ea+(gap-a)*eb)/(b-a)
    return points[-1][1]


def analysis(study, study_sha, p):
    entries = []
    for c in study['cases']:
        query = {row['query_id']: row for row in [c['shared_origin']]+c['queries']}
        x = [query[edge['left']]['primal'] for edge in c['segments']]
        x.append(query[c['segments'][-1]['right']]['primal'])
        vertices = [{'rate_gap_mm_per_1000': v['D'], 'coordinate_allowance_mm': v['E']} for v in x]
        weights = [Q(query[edge['certificate']]['weight_for_gap']) for edge in c['segments']]
        assert Q(vertices[0]['rate_gap_mm_per_1000']) == 0
        assert Q(vertices[-1]['rate_gap_mm_per_1000']) == Q(c['least_gap_for_independent_mm_per_1000'])
        assert Q(vertices[-1]['coordinate_allowance_mm']) == Q(c['independent_limit_mm'])
        assert len(weights)+1 == len(vertices) and all(a >= b > 0 for a, b in zip(weights, weights[1:]))
        half = Q(c['least_gap_for_half_penalty_mm_per_1000'])
        cap = Q(c['least_gap_for_independent_mm_per_1000'])
        assert 0 < half < cap
        differences = c['queries'][0]['profile']['signed_gaps_mm_per_1000']
        entries.append({'margin': c['margin'], 'breakpoints': vertices, 'support_weights': weights,
                        'first_complete_relief_gap_mm_per_1000': cap, 'half_relief_gap_mm_per_1000': half,
                        'independent_floor_mm': c['independent_limit_mm'], 'shared_allowance_mm': c['shared_allowance_mm'],
                        'sharing_penalty_mm': Q(c['shared_allowance_mm'])-Q(c['independent_limit_mm']),
                        'binding_nominal_loads_on_complete_relief_witness': sorted(
                            (g for g, d in differences.items() if abs(Q(d)) == cap), key=Q),
                        'fraction_of_complete_relief_gap_at_half_relief': half/cap})
    assert [r['margin'] for r in entries] == p['margins']
    comparisons = []
    for a, b in zip(entries, entries[1:]):
        left, right = a['breakpoints'], b['breakpoints']
        probes = sorted({Q(v['rate_gap_mm_per_1000']) for v in left+right})
        increases = [allowance_at(right, gap)-allowance_at(left, gap) for gap in probes]
        assert all(d >= 0 for d in increases)
        comparisons.append({'margins': [a['margin'], b['margin']], 'union_breakpoints_checked': len(probes),
                            'extreme_allowance_increases_mm': [min(increases), max(increases)]})
    return {'status': 'PASS', 'study_sha256': study_sha, 'frontiers': entries, 'counts': study['counts'],
            'exact_cross_margin_nesting': comparisons, 'physical_validation': False}


def contracts(study, created):
    parent = record.load(PARENT)
    assert parent['payload_sha256'] == record.PINS['results/study.json']
    assert not validate(parent, 'artifact', root=OWNER) and not verify_payloads(parent, root=OWNER)
    sources = ['urn:sha256:'+h for h in [*record.PINS.values(), bundle.SCIENCE_PIN]]
    revision = 'sha256:'+study['freeze_sha256']

    def errors(doc):
        found = validate(doc, 'artifact', root=OWNER) + verify_payloads(doc, root=OWNER)
        for key, value in [('units', UNITS), ('producer_version', revision), ('evidence_class', 'derived')]:
            if doc[key] != value:
                found.append({'code': 'rate_sharing_'+key, 'path': key})
        if doc['provenance']['source_refs'] != sources or doc['provenance']['parent_artifact_ids'] != [parent['artifact_id']]:
            found.append({'code': 'rate_sharing_source', 'path': 'provenance'})
        return found

    payloads, rejections = {}, []
    roles = [('freeze', 'freeze.json'), ('study', 'results/study.json'),
             ('full-study', 'results/'+bundle.ARCHIVE), ('audit', 'results/audit.json')]
    for name, path in roles:
        payload = STAGE/path
        obj = {'schema_version': '0.1.0', 'artifact_id': f'AE-05:rate-sharing:1.0.2:{name}',
               'artifact_type': 'CrossRecordRateSharingFrontier', 'project_id': 'AE-05',
               'producer_version': revision, 'payload_schema': f'ae05/rate-sharing/{name}/1.0.2',
               'payload_path': str(payload.relative_to(OWNER)), 'payload_sha256': record.sha(payload),
               'units': UNITS, 'evidence_class': 'derived', 'limitations': study['limits'],
               'provenance': {'created_at': created, 'producer_revision': revision, 'source_refs': sources,
                              'parent_artifact_ids': [parent['artifact_id']]}}
        assert not errors(obj)
        payloads[PREFIX+name+'.artifact.json'] = obj
        for case, mutation in [('hash', {'payload_sha256': '0'*64}), ('producer', {'producer_version': 'main'}),
                               ('units', {'units': {**UNITS, 'rate_gap': 'mm/cycle'}}),
                               ('source', {'provenance': {**obj['provenance'], 'source_refs': sources[:-1]}})]:
            found = errors({**obj, **mutation})
            assert found, (name, case)
            rejections.append({'role': name, 'case': case, 'rejected': True, 'structured_errors': found})
    return payloads, rejections


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    paths = {'freeze': STAGE/'freeze.json', 'study': STAGE/'results/study.json',
             'full-study': STAGE/'results'/bundle.ARCHIVE, 'audit': STAGE/'results/audit.json'}
    pins = {n: record.sha(path) for n, path in paths.items()}
    protocol, science_protocol = bundle.checked(pins['freeze'])
    s, proof = record.load(paths['study']), record.load(paths['audit'])
    assert s['status'] == proof['status'] == 'PASS' and s['counts'] == proof['counts']
    assert pins['freeze'] == s['freeze_sha256'] == proof['freeze_sha256'] and pins['study'] == proof['study_sha256']
    assert proof['complete_nonnegative_gap_domain_checked'] is True
    manifest = s['full_report']
    full, _ = bundle.read_full(paths['study'].parent, manifest, protocol)
    assert s == bundle.summarize(full, pins['freeze'], manifest)
    assert pins['full-study'] == manifest['gzip_sha256'] == proof['gzip_sha256']
    assert manifest['canonical_sha256'] == proof['scientific_study_sha256']
    assert s['scientific_freeze_sha256'] == proof['scientific_freeze_sha256'] == bundle.SCIENCE_PIN
    name = PREFIX+'portable.json'
    created = record.load(OUT/name)['created_at'] if a.check else datetime.now(timezone.utc).isoformat()
    derived, refusals = contracts(s, created)
    data = analysis(full, pins['study'], science_protocol)
    derived[name] = {'status': 'PASS', 'created_at': created, 'pins': pins, 'checks': refusals,
                     'artifact_sha256': {n: record.result_digest(v) for n, v in derived.items()},
                     'analysis_sha256': record.result_digest(data), 'physical_validation': False}
    derived[PREFIX+'analysis.json'] = data
    if not a.check:
        assert all(not (OUT/n).exists() for n in derived)
    for n, document in derived.items():
        if a.check:
            assert (OUT/n).read_bytes() == record.encoded(document), n
        else:
            record.write(OUT/n, document)
    print('PASS: exact cross-margin comparisons, four FND-01 envelopes, sixteen artifact refusals')


if __name__ == '__main__':
    main()
