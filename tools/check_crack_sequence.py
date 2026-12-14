"""Twelve full numerical report refusals and six FND raw-payload admissions."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]; OUT = OWNER/'docs/results/2026/11-19'; STAGE = OWNER/'successors/crack-sequence-v1'
sys.path.insert(0, str(STAGE)); import records; import audit
from analyze_crack_sequence import FREEZE, STUDY, AUDIT


def save_or_check(name, value, check):
    if check:
        assert (OUT/name).read_bytes() == records.encoded(value), name
    else:
        records.write(OUT/name, value)


def negative(check):
    protocol = records.checked(FREEZE); inputs = records.load(STAGE/'inputs.json')
    assert records.sha(STAGE/'results/study.json') == STUDY and records.sha(STAGE/'results/audit.json') == AUDIT
    report = records.load(STAGE/'results/study.json'); checks = []
    def variant(name, change):
        forged = deepcopy(report); change(forged)
        try:
            audit.verify(forged, protocol, inputs, FREEZE, STUDY)
        except ValueError as exc:
            checks.append({'mutation': name, 'rejected': True, 'reason': str(exc)})
        else:
            raise AssertionError('forged complete report accepted: '+name)
    def during(r):
        return next(row for row in r['rows'] if row['outcome'] == 'FRACTURE_DURING_BLOCK')
    def unexecuted(r):
        return next(item for row in r['rows'] for item in row['attained_blocks'] if item['status'] == 'UNEXECUTED')
    variant('case_removed', lambda r: r['rows'].pop())
    variant('source_binding_forged', lambda r: r.__setitem__('source_binding_sha256', '0'*64))
    variant('physical_validation_promoted', lambda r: r.__setitem__('physical_validation', True))
    variant('counterfactual_continuation_promoted', lambda r: r['rows'][0].__setitem__('untruncated_continuation_is_attained_after_fracture', True))
    variant('threshold_branch_flipped', lambda r: r['rows'][0]['untruncated_blocks'][0].__setitem__('threshold_active', False))
    variant('state_endpoint_shifted', lambda r: r['rows'][0]['untruncated_blocks'][0].__setitem__('end_x_dyadic', [0, 0]))
    variant('active_dose_changed', lambda r: r['rows'][0].__setitem__('untruncated_active_dose_exact', '100'))
    variant('during_event_time_erased', lambda r: during(r)['first_event'].__setitem__('global_tau_dyadic', [0, 0]))
    variant('event_loading_block_forged', lambda r: during(r)['first_event'].__setitem__('block', 'unknown'))
    variant('unexecuted_crack_filled_with_zero', lambda r: unexecuted(r).__setitem__('end_x_dyadic', [0, 0]))
    variant('physical_remaining_life_fabricated', lambda r: r.__setitem__('physical_remaining_life', 100))
    variant('group_order_result_flipped', lambda r: r['groups'][0].__setitem__('untruncated_endpoint_order_dependent', True))
    assert not {'kernel', 'bounds', 'study'}.intersection(sys.modules)
    save_or_check('crack-sequence-negative-reports.json', {'status': 'PASS', 'complete_report_tamper_rejections': len(checks),
                  'checks': checks, 'source_sha256': records.sha(Path(__file__)), 'primary_numerical_modules_imported': False,
                  'scope': 'Twelve specific complete-report mutations passed to the full Decimal110 numerical verifier;not exhaustive or formal.'}, check)
    print({'status': 'PASS', 'complete_report_tamper_rejections': len(checks)})


def contracts(check):
    records.checked(FREEZE); sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    envelopes = []; controls = []
    for role, path in [('freeze', STAGE/'freeze.json'), ('source-binding', STAGE/'source-binding.json'), ('inputs', STAGE/'inputs.json'),
                       ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'), ('analysis', OUT/'crack-sequence-analysis.json')]:
        name = 'crack-sequence-'+role+'.artifact.json'; created = records.load(OUT/name)['provenance']['created_at'] if check else datetime.now(timezone.utc).isoformat()
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-05:crack-sequence:1.0.0:'+role, 'artifact_type': 'DimensionlessCrackSequence'+role.title(),
               'project_id': 'AE-05', 'producer_version': 'sha256:'+FREEZE, 'evidence_class': 'derived', 'payload_path': str(path.relative_to(OWNER)),
               'payload_sha256': records.sha(path), 'payload_schema': 'ae05/crack-sequence-'+role+'/1.0.0',
               'units': {'crack_ratio_x': '1', 'normalized_exposure_tau': '1', 'normalized_intensity': '1'},
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                              'source_refs': ['urn:sha256:'+FREEZE, 'urn:sha256:'+STUDY, 'urn:sha256:'+AUDIT],
                              'parent_artifact_ids': [] if role == 'freeze' else ['AE-05:crack-sequence:1.0.0:freeze']},
               'limitations': ['Authored dimensionless m2growth,hard threshold and sharp fracture barrier;no measured material coefficient,C,Kc,geometry,a_ref or dimensional cycle conversion.',
                               'Six permutations match planned load/duration histograms. Attained exposure stops at first entry or growth fracture;unexecuted blocks do not acquire zero crack or invented failure labels.',
                               'Untruncated post-fracture growth is a counterfactual composition diagnostic,never attained growth or remaining life. Event-free by planned end is not a failure.',
                               'The mathematical high-first endpoint ordering is not a physical overload-retardation claim. Mean-stress,threshold,geometry,small-crack,plasticity,closure and environment transfer remain uncalibrated.',
                               'No prior published lifetime or coupon row and no AE03 cycle-reduction order is used as crack chronology. All earlier fatigue/RUL/coverage and replay failures remain intact.',
                               'Independent Decimal110checks qualify the stated equations with shared written assumptions. FND checks structure/raw integrity,not physics. No new observation,qualified curve,physical life,maintenance limit,source export,fresh installation or operating authority.']}
        assert not validate(obj, 'artifact', root=OWNER), validate(obj, 'artifact', root=OWNER)
        assert not verify_payloads(obj, root=OWNER)
        save_or_check(name, obj, check); envelopes.append({'role': role, 'path': name, 'sha256': records.sha(OUT/name)})
        for key, value in [('payload_sha256', '0'*64), ('payload_path', '../escape.json'), ('schema_version', '99')]:
            forged = deepcopy(obj); forged[key] = value; errors = validate(forged, 'artifact', root=OWNER)
            assert errors; controls.append({'role': role, 'mutation': key, 'rejected': True, 'errors': errors})
    save_or_check('crack-sequence-fnd.json', {'status': 'PASS', 'envelopes': envelopes, 'tamper_rejections': len(controls),
                  'checks': controls, 'FND_source_changed': False, 'physical_validation': False, 'operating_authority': 'none'}, check)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'tamper_rejections': len(controls)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('negative', 'contracts')); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    if args.mode == 'negative':
        negative(args.check)
    else:
        contracts(args.check)
