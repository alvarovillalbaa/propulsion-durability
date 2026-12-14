"""Source reconciliation only;no lifetime refit or scientific outcome replacement."""
import argparse
import record
import reconcile

def run(pin, acquisition_sha):
    record.checked(pin); path = record.HERE/'results/acquisition.json'
    if record.sha(path) != acquisition_sha: raise ValueError('external acquisition pin')
    acq = record.load(path); specs = record.load(record.HERE/'requests.json')['sources']
    if acq['status'] != 'PASS' or len(acq['rows']) != 2: raise ValueError('both complete official sources required')
    bodies = {}
    for source, spec in zip(acq['rows'], specs, strict=True):
        path = record.HERE/source['body']['path']
        if source['id'] != spec['id'] or source['url'] != spec['url'] or source['effective_url'] not in spec['allowed_effective_urls'] or path.parent != record.HERE/'raw' or record.sha(path) != source['body']['sha256']: raise ValueError('official source identity or hash')
        bodies[spec['id']] = path.read_bytes()
    old = record.OWNER/'successors/nist-fatigue-tail-v1'; prior = record.load(old/'results/study.json')
    result = reconcile.reconcile(bodies['data'], bodies['background'], (old/'sources/nist-background-table.txt').read_bytes(), prior['source_records'])
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'acquisition_sha256': acquisition_sha,
        'prior_study_sha256': record.sha(old/'results/study.json'), 'prior_audit_sha256': record.sha(old/'results/independent.json'),
        'prior_source_card_sha256': record.sha(old/'source-card.json'), 'reconciliation': result, 'prior_models_or_outcomes_changed': False,
        'raw_HTTP_bodies_retained': True, 'new_source_observations': 0, 'new_physical_tests': 0, 'new_untouched_holdout': False,
        'physical_unit_identity_recovered': False, 'censoring_or_rounding_mechanism_verified': False, 'IID_sampling_verified': False,
        'qualified_material_or_component_life': False, 'operating_authority': 'none'}

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('capture', 'replay')); p.add_argument('--freeze-sha256', required=True); p.add_argument('--acquisition-sha256', required=True); p.add_argument('--study-sha256'); a = p.parse_args()
    path = record.HERE/'results/study.json'
    if a.mode == 'capture' and path.exists(): raise ValueError('preserve first reconciliation')
    if a.mode == 'replay' and record.sha(path) != a.study_sha256: raise ValueError('external reconciliation pin')
    result = run(a.freeze_sha256, a.acquisition_sha256)
    if a.mode == 'capture': record.write(path, result)
    elif record.encoded(result) != path.read_bytes(): raise ValueError('exact reconciliation replay')
    print({'status': 'PASS', 'mode': a.mode, 'sha256': record.sha(path)})
