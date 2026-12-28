"""Matched later cutoff; retain every source/arm/target including abstentions."""
import argparse
from collections import Counter
import copy
from fractions import Fraction as Q
import hashlib
import model
import records


def summary(cases):
    scored = [c['evaluation'] for c in cases if c['evaluation']['status'] == 'OBSERVED_REACH_SCORED']
    def mean(key):
        return None if not scored else [str(sum((Q(r[key][i]) for r in scored), Q(0)) / len(scored)) for i in range(2)]
    return {'scheduled': len(cases), 'status_counts': dict(Counter(c['evaluation']['status'] for c in cases)),
            'elapsed_diagnostics': dict(Counter(r['elapsed_diagnostic'] for r in scored)),
            'total_diagnostics': dict(Counter(r['total_diagnostic'] for r in scored)),
            'total_within_but_elapsed_outside': sum(r['total_diagnostic'] == 'WITHIN_10_PERCENT' and r['elapsed_diagnostic'] == 'OUTSIDE_10_PERCENT' for r in scored),
            'mean_elapsed_relative_absolute_error': mean('elapsed_relative_absolute_error'),
            'mean_total_relative_absolute_error': mean('total_relative_absolute_error'),
            'fracture_orders': dict(Counter(c['evaluation']['fracture_order'] for c in cases if c['evaluation']['status'] == 'FRACTURE_BEFORE_REACH_UNSCORED'))}


def isolation(rows, names):
    checks = []
    def signature(payload):
        return records.encoded([None if payload is None else model.predict(payload, arm, target) for arm in model.ARMS for target in model.TARGETS])
    for row in rows:
        before = model.prefix(row)
        predictions = signature(before)
        for name in names:
            fake = copy.deepcopy(row)
            if name == 'life':
                fake['source_fields']['Nf_cycles'].update(status='REPORTED_VALUE', value_exact='1')
            elif name == 'future_reaches':
                for key in ['N_at_1.0mm', 'N_at_2.5mm']:
                    fake['source_fields'][key].update(status='REPORTED_VALUE', value_exact='1')
            elif name == 'future_status':
                for key in ['N_at_1.0mm', 'N_at_2.5mm']:
                    fake['source_fields'][key].update(status='FAILED_BEFORE_REACH', value_exact=None)
            elif name == 'mechanism':
                fake.update(first_crack_token='aS', posthoc_source_mechanism='future-label', surface_interaction_a=True)
            elif name == 'source_fit':
                for key in ['B_per_cycle', 'linear_extent_mm', 'penetration_c_mm']:
                    fake['source_fields'][key].update(value_exact='999999999')
            elif name == 'loading_context':
                fake.update(R_exact='999', Smax_MPa_exact='0')
            elif name == 'identity':
                fake.update(record_id='future-biased-identity', pdf_page=999, row_on_page=999)
            elif name == 'future_label':
                fake['future_remaining_life'] = 0
            else:
                raise ValueError('unregistered future mutation')
            after = model.prefix(fake)
            assert after == before and signature(after) == predictions
            checks.append({'record_id': row['record_id'], 'mutation': name, 'identical_prefix_and_predictions': True})
    available = sum(model.prefix(r) is not None for r in rows)
    return {'checks': checks, 'mutations_checked': len(checks), 'prediction_slots_compared': len(checks) * 6,
            'non_null_prediction_comparisons': available * len(names) * 6,
            'abstention_comparisons': (len(rows) - available) * len(names) * 6,
            'physical_acquisition_chronology_authenticated': False}


def run(pin):
    records.checked(pin)
    inp = records.load(records.HERE / 'inputs.json')
    rows = records.parent_rows()
    features, cases = [], []
    for row in rows:
        payload = model.prefix(row)
        digest = None if payload is None else hashlib.sha256(records.encoded(payload)).hexdigest()
        fitted = None if payload is None else model.fit(payload)
        features.append({'record_id': row['record_id'], 'payload': payload, 'payload_sha256': digest, 'fitted_surface_power': fitted})
        for arm in model.ARMS:
            for target, key in zip(model.TARGETS, inp['target_fields'], strict=True):
                prediction = None if payload is None else model.predict(payload, arm, target, fitted)
                outcome = row['source_fields'][key]
                cases.append({'record_id': row['record_id'], 'arm': arm, 'target_surface_c_mm_exact': target, 'prefix_sha256': digest,
                              'prediction': prediction, 'source_outcome_status': outcome['status'],
                              'evaluation': model.evaluate(prediction, outcome, row['source_fields']['Nf_cycles'])})
    counts = {'source_rows': len(rows), 'anonymous_prefixes': sum(f['payload'] is not None for f in features),
              'scheduled_predictions': len(cases), 'status_counts': dict(Counter(c['evaluation']['status'] for c in cases))}
    assert len(rows) == inp['source_rows'] and len(cases) == inp['scheduled_prediction_slots']
    return {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'source_intake_sha256': records.sha(records.INTAKE / 'results/study.json'),
            'parent_comparison_sha256': records.sha(records.PARENT / 'results/study.json'), 'features': features, 'cases': cases,
            'summaries': {arm: summary([c for c in cases if c['arm'] == arm]) for arm in model.ARMS}, 'counts': counts,
            'future_isolation': isolation(rows, inp['future_mutations']), 'new_measurements': 0, 'untouched_holdout': False,
            'independent_source_transcription_review': False, 'physical_acquisition_chronology_authenticated': False,
            'material_growth_law_identified': False, 'native_predictor_training_or_scoring': False,
            'component_life_or_inspection_limit': False, 'physical_uncertainty_bounds': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['capture', 'replay'])
    p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--study-sha256')
    args = p.parse_args()
    path = records.HERE / 'results/study.json'
    if args.mode == 'capture' and path.exists():
        raise ValueError('preserve first capture')
    if args.mode == 'replay' and records.sha(path) != args.study_sha256:
        raise ValueError('external study pin')
    obj = run(args.freeze_sha256)
    if args.mode == 'capture':
        records.write(path, obj)
    elif path.read_bytes() != records.encoded(obj):
        raise ValueError('exact study replay')
    print({'status': 'PASS', 'mode': args.mode, 'sha256': records.sha(path), 'counts': obj['counts']})
