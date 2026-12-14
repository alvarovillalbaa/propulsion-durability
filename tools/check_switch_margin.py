"""Verify the durability switch margin and its portable evidence envelopes."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
from hashlib import sha256
import sys

OWNER = Path(__file__).resolve().parents[1]
OUT = OWNER/'docs/results/2026/11-24'
STAGE = OWNER/'successors/switch-margin-v1'
sys.path.insert(0, str(STAGE))
import audit
import record

def admitted(freeze,study_sha,audit_sha):
    p = record.checked(freeze)
    study, verification = STAGE/'results/study.json', STAGE/'results/audit.json'
    assert record.sha(study) == study_sha and record.sha(verification) == audit_sha
    result = record.load(study)
    assert record.encoded(audit.check(result, freeze, study_sha, p)) == verification.read_bytes()
    return result, p


def verify_negative(result, protocol, freeze, study_sha):
    checks = []
    mutations = {
        'incompatible_scope': lambda r: r.update(physical_validation=True),
        'invented_continuum_optimum': lambda r: r.update(intermediate_optima_claimed_exact=True),
        'forged_off_face_loss': lambda r: r['cases'][0].update(off_face_loss_factor='-1'),
        'illegally_early_switch': lambda r: r['roles'][0]['witness']['bridges'][0].update(chosen_switch_N='0'),
        'negative_dual_weight': lambda r: r['roles'][0]['dual_support'][0].update(weight='-1'),
        'omitted_margin_role': lambda r: r['roles'].pop(0),
    }
    for name, mutate in mutations.items():
        modified = deepcopy(result)
        mutate(modified)
        try:
            audit.check(modified, freeze, study_sha, protocol)
        except ValueError as exc:
            assert str(exc)
            checks.append({'case': name, 'rejected': True, 'reason': str(exc)})
        else:
            raise AssertionError(name)
    return checks


def contracts(result, protocol, created, freeze):
    from research_contracts import validate, verify_payloads

    parent_path = OWNER/'docs/results/2026/11-21/open-gap-study.artifact.json'
    source = record.load(parent_path)
    assert source['payload_sha256'] == record.OPEN_PINS['results/study.json']
    assert validate(source, 'artifact', root=OWNER)+verify_payloads(source, root=OWNER) == []
    sources = ['urn:sha256:'+v for pins in record.PINS.values() for v in pins.values()]
    sources.append('urn:sha256:'+record.sha(STAGE/'source-binding.json'))
    producer = 'sha256:'+freeze
    parent_ids = [source['artifact_id']]

    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        for name, value in [('units', protocol['units']), ('producer_version', producer), ('evidence_class', 'derived')]:
            if obj[name] != value:
                found.append({'code': 'switch_margin_'+name, 'path': name})
        provenance = obj['provenance']
        if provenance['source_refs'] != sources or provenance['parent_artifact_ids'] != parent_ids or provenance['producer_revision'] != producer:
            found.append({'code': 'switch_margin_source_graph', 'path': 'provenance'})
        return found

    artifacts, checks = {}, []
    for name, location in [('freeze', 'freeze.json'), ('study', 'results/study.json'), ('audit', 'results/audit.json')]:
        payload = STAGE/location
        obj = {'schema_version': '0.1.0', 'artifact_id': f'AE-05:switch-margin:1.0.0:{name}',
            'project_id': 'AE-05', 'artifact_type': 'ExactSwitchMarginEvidence', 'producer_version': producer,
            'payload_schema': f'ae05/switch-margin/{name}/1.0.0', 'payload_path': str(payload.relative_to(OWNER)),
            'payload_sha256': record.sha(payload), 'units': protocol['units'], 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': producer, 'source_refs': sources,
                'parent_artifact_ids': parent_ids}, 'limitations': protocol['limits']}
        assert not errors(obj), errors(obj)
        artifacts[f'switch-margin-{name}.artifact.json'] = obj
        mutations = {'payload_hash': ('payload_sha256', '0'*64), 'producer': ('producer_version', 'main'),
            'units': ('units', {**protocol['units'], 'coordinate': 'm'})}
        if name == 'study':
            mutations['false_empirical'] = ('evidence_class', 'empirical')
            mutations['wrong_parent'] = ('provenance', {**obj['provenance'], 'parent_artifact_ids': []})
            mutations['missing_source'] = ('provenance', {**obj['provenance'], 'source_refs': sources[:-1]})
        for label, (field, value) in mutations.items():
            found = errors({**obj, field: value})
            assert found, (name, label)
            checks.append({'artifact': name, 'case': label, 'rejected': True, 'structured_errors': found})
    return artifacts, {'status': 'PASS', 'created_at': created, 'source_ref_count': len(sources),
        'source_parent_artifact_sha256': record.sha(parent_path), 'margin_roles_checked': result['counts']['roles'],
        'checks': checks, 'physical_validation': False, 'new_measurements': 0}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    for phase in ('freeze','study','audit'):
        cli.add_argument('--'+phase+'-sha256', required=True)
    args = cli.parse_args()
    result, protocol = admitted(args.freeze_sha256,args.study_sha256,args.audit_sha256)
    name = 'switch-margin-portable.json'
    created = record.load(OUT/name)['created_at'] if args.check else datetime.now(timezone.utc).isoformat()
    payloads, receipt = contracts(result, protocol, created, args.freeze_sha256)
    receipt['negative_report_checks'] = verify_negative(result, protocol, args.freeze_sha256, args.study_sha256)
    receipt['artifact_sha256'] = {name: sha256(record.encoded(body)).hexdigest() for name, body in payloads.items()}
    payloads[name] = receipt
    if not args.check:
        assert all(not (OUT/n).exists() for n in payloads)
    for name, body in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == record.encoded(body), name
        else:
            record.write(OUT/name, body)
    print(json.dumps({'status': 'PASS', 'artifact_envelopes': len(receipt['artifact_sha256']),
        'envelope_refusals': len(receipt['checks']), 'report_refusals': len(receipt['negative_report_checks'])}))


if __name__ == '__main__':
    main()
