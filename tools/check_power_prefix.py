"""Reject whole-report forgeries and bind derived evidence with exact units."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/surface-power-prefix-v1'
OUT = OWNER / 'docs/results/2026/11-19'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
import records
import audit
FREEZE = 'e634fdd48ae2aa0c4930b364c6350bc26beb3d8f5f6b0388cb7c387ab3ff4145'


def negative(check=False):
    original = records.load(STAGE / 'results/study.json')
    mutations = [
        ('missing-source-row', lambda d: d['features'].pop()),
        ('missing-prediction', lambda d: d['cases'].pop()),
        ('future-feature-injection', lambda d: d['features'][0]['payload'].update(failure_life='1')),
        ('changed-cutoff', lambda d: d['cases'][0]['prediction'].update(cutoff_cycles_exact='1')),
        ('zero-exponent-clipping', lambda d: d['features'][0]['fitted_surface_power'].update(surface_power_exponent_interval=['0', '0'])),
        ('false-root-bracket', lambda d: d['features'][0]['fitted_surface_power'].update(s_interval=['0', '0'])),
        ('erased-time-width', lambda d: d['cases'][0]['prediction'].update(elapsed_cycles=['0', '0'])),
        ('missing-prefix-admitted', lambda d: next(f for f in d['features'] if f['payload'] is None).update(payload=d['features'][0]['payload'])),
        ('fracture-imputed-as-observation', lambda d: next(c for c in d['cases'] if c['evaluation']['status'] == 'FRACTURE_BEFORE_REACH_UNSCORED')['evaluation'].update(status='OBSERVED_REACH_SCORED')),
        ('candidate-success-promotion', lambda d: d['summaries']['three_event_power']['elapsed_diagnostics'].update(WITHIN_10_PERCENT=78)),
        ('isolation-inventory-erased', lambda d: d['future_isolation'].update(mutations_checked=0)),
        ('physical-material-promotion', lambda d: d.update(material_growth_law_identified=True))]
    audit.verify(original, FREEZE)
    checks = []
    for name, mutate in mutations:
        fake = copy.deepcopy(original)
        mutate(fake)
        assert fake != original
        try:
            audit.verify(fake, FREEZE)
        except (AssertionError, ValueError, KeyError) as error:
            checks.append({'case': name, 'rejected': True, 'exception_type': type(error).__name__})
        else:
            raise AssertionError('forgery accepted:' + name)
    obj = {'status': 'PASS', 'complete_report_corruptions_refused': len(checks), 'checks': checks,
           'checker_sha256': records.sha(Path(__file__)), 'study_sha256': records.sha(STAGE / 'results/study.json')}
    path = OUT / 'power-prefix-negative.json'
    if check:
        assert path.read_bytes() == records.encoded(obj)
    else:
        records.write(path, obj)
    print({'status': 'PASS', 'complete_report_corruptions_refused': len(checks)})


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    records.checked(FREEZE)
    path = OUT / 'power-prefix-fnd.json'
    created = records.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    specs = [('freeze', STAGE / 'freeze.json'), ('source-binding', STAGE / 'source-binding.json'),
             ('study', STAGE / 'results/study.json'), ('audit', STAGE / 'results/audit.json'), ('analysis', OUT / 'power-prefix-analysis.json')]
    units = {'surface_coordinate': 'mm', 'cycles': 'cycle', 'surface_power_exponent': '1', 'relative_error': '1', 'timing_ratio': '1'}
    artifacts, checks = [], []
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER) + verify_payloads(obj, root=OWNER)
        if obj['units'] != units:
            found += [{'code': 'surface_power_prefix_units', 'path': 'units'}]
        return found
    for name, payload in specs:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-05:surface-power-prefix:1.0.0:' + name, 'project_id': 'AE-05',
               'artifact_type': 'SurfacePowerPrefixEvidence', 'producer_version': 'sha256:' + FREEZE,
               'payload_schema': 'ae05/surface-power-prefix/' + name + '/1.0.0', 'payload_path': str(payload.relative_to(OWNER)),
               'payload_sha256': records.sha(payload), 'units': units, 'evidence_class': 'derived',
               'provenance': {'created_at': created, 'producer_revision': 'sha256:' + FREEZE, 'source_refs': ['urn:sha256:' + FREEZE], 'parent_artifact_ids': []},
               'limitations': ['Retrospective matched0.5mmcutoff comparison on43exposed NASA table rows;three observed surface events only. No untouched holdout,physical source chronology or independent transcription review.',
                   'Three-event power fits one additional mathematical exponent. It underperforms the matched fixed log baseline on the authored10percent diagnostic and mean remaining-time error;no exponent clipping or case removal.',
                   'Decimal100outer arithmetic and separateDecimal160checks share transcendental primitives and equations. Numerical enclosures are not physical uncertainty or predictive coverage.',
                   'Fracture,missing prefix and lost/unreported source statuses remain explicit;no failure or future reach is imputed. Surface-coordinate exponent is not a material Paris exponent or installed-blade law.',
                   'No native predictor training/admission,material or component-life identification,inspection limit,hardware,publication or operating authority. FND identity is not scientific/physical validation.']}
        assert not errors(obj), errors(obj)
        target = OUT / ('power-prefix-' + name + '.artifact.json')
        if check:
            assert target.read_bytes() == records.encoded(obj)
        else:
            records.write(target, obj)
        artifacts.append({'path': target.name, 'sha256': records.sha(target)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0' * 64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['surface_coordinate'] = 'm'
            found = errors(fake)
            assert found
            checks.append({'artifact': name, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    obj = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks, 'structured_tamper_refusals': len(checks),
           'new_observation_dataset_claimed': False, 'independent_physical_source_review': False, 'FND_source_changed': False}
    if check:
        assert path.read_bytes() == records.encoded(obj)
    else:
        records.write(path, obj)
    print({'status': 'PASS', 'FND_artifacts': len(artifacts), 'structured_tamper_refusals': len(checks)})


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['negative', 'contracts'])
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    globals()[args.mode](args.check)
