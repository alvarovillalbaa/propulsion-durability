"""Separate CSV/Decimal160 root checks plus immutable independent score code."""
import argparse
from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import hashlib
import records

ARMS = ['last_interval_linear', 'last_interval_log', 'three_event_power']
TARGETS = ['1', '5/2']


def decimal(q):
    q = F(q)
    return D(q.numerator) / D(q.denominator)


def integral(a, b, s):
    a, b = D(a), D(b)
    return (b / a).ln() if not s else ((s * b.ln()).exp() - (s * a.ln()).exp()) / s


def check_fit(obj, ns):
    expected_ratio = F(ns[2] - ns[1], ns[1] - ns[0])
    assert set(obj) == {'timing_ratio_exact', 's_interval', 'surface_power_exponent_interval', 'exact_integer_root', 'material_Paris_exponent_identified'}
    assert F(obj['timing_ratio_exact']) == expected_ratio and not obj['material_Paris_exponent_identified']
    lo, hi = map(F, obj['s_interval'])
    assert lo <= hi and hi - lo <= F(1, 2**90)
    assert list(map(F, obj['surface_power_exponent_interval'])) == [1 - hi, 1 - lo]
    if lo == hi:
        assert lo.denominator == 1 and lo != 0 and obj['exact_integer_root']
        k = int(lo)
        assert (F(5) ** k - F(2) ** k) / (F(2) ** k - 1) == expected_ratio
        return decimal(lo), True
    assert not obj['exact_integer_root']
    target = decimal(expected_ratio)
    low, high = decimal(lo), decimal(hi)
    assert integral(2, 5, low) / integral(1, 2, low) < target < integral(2, 5, high) / integral(1, 2, high)
    for _ in range(160):
        mid = (low + high) / 2
        ratio = integral(2, 5, mid) / integral(1, 2, mid)
        if ratio < target:
            low = mid
        else:
            high = mid
    return (low + high) / 2, False


def verify(study, pin):
    records.checked(pin)
    inp = records.load(records.HERE / 'inputs.json')
    lines = (records.INTAKE / 'table-I.csv').read_text().splitlines()
    headings = lines[0].split(',')
    source = [dict(zip(headings, line.split(','), strict=True)) for line in lines[1:]]
    parent = records.parent_rows()
    inherited = records.inherited_score_audit()
    assert len(source) == len(parent) == len(study['features']) == 43 and len(study['cases']) == 258
    features, cases = [], []
    fits = exact_roots = linear = logarithmic = power = 0
    with localcontext() as ctx:
        ctx.prec = 160
        for i, (fields, row, feature) in enumerate(zip(source, parent, study['features'], strict=True)):
            rid = 'NASA-TN-D-8224:tableI:p' + fields['pdf_page'] + ':row' + fields['row_on_page']
            assert rid == row['record_id']
            tokens = [fields[k] for k in inp['prefix_fields']]
            if all(t.isdigit() for t in tokens):
                ns = list(map(int, tokens))
                assert 0 <= ns[0] < ns[1] < ns[2]
                payload = {'schema': 'surface-power-prefix/1', 'units': {'surface_coordinate': 'mm', 'cycles': 'cycle'},
                           'events': [{'surface_c_mm_exact': c, 'cycles_exact': n} for c, n in zip(inp['prefix_surface_c_mm'], tokens, strict=True)]}
                digest = hashlib.sha256(records.encoded(payload)).hexdigest()
                fitted = feature['fitted_surface_power']
                root, exact = check_fit(fitted, ns)
                fits += 1
                exact_roots += exact
            else:
                payload = digest = fitted = root = None
                assert feature['fitted_surface_power'] is None
            expected_feature = {'record_id': rid, 'payload': payload, 'payload_sha256': digest, 'fitted_surface_power': fitted}
            assert feature == expected_feature
            features.append(expected_feature)
            for ai, arm in enumerate(ARMS):
                for ti, target in enumerate(TARGETS):
                    obj = study['cases'][i * 6 + ai * 2 + ti]
                    prediction = obj['prediction']
                    if payload is None:
                        assert prediction is None
                    else:
                        assert set(prediction) == {'cutoff_cycles_exact', 'elapsed_cycles', 'reach_cycles'} and prediction['cutoff_cycles_exact'] == tokens[2]
                        elapsed = list(map(F, prediction['elapsed_cycles']))
                        reach = list(map(F, prediction['reach_cycles']))
                        assert 0 < elapsed[0] <= elapsed[1] and elapsed[1] - elapsed[0] <= F(1, 10**18)
                        assert reach == [ns[2] + v for v in elapsed]
                        z = decimal(F(target) * 10)
                        if ai == 0:
                            exact_time = (ns[2] - ns[1]) * (F(target) - F(1, 2)) / F(3, 10)
                            assert elapsed == [exact_time, exact_time]
                            linear += 1
                        else:
                            s = D(0) if ai == 1 else root
                            if ai == 2 and exact:
                                k = int(s)
                                exact_time = (ns[2] - ns[1]) * ((F(target) * 10) ** k - F(5) ** k) / (F(5) ** k - F(2) ** k)
                                assert elapsed == [exact_time, exact_time]
                            else:
                                expected = D(ns[2] - ns[1]) * integral(5, z, s) / integral(2, 5, s)
                                assert decimal(elapsed[0]) <= expected <= decimal(elapsed[1])
                            logarithmic += ai == 1
                            power += ai == 2
                    key = inp['target_fields'][ti]
                    token = fields[key]
                    status = {'b': 'FAILED_BEFORE_REACH', 'd': 'MEASUREMENT_LOST', '---': 'NOT_REPORTED'}.get(token, 'REPORTED_VALUE')
                    expected_case = {'record_id': rid, 'arm': arm, 'target_surface_c_mm_exact': target, 'prefix_sha256': digest,
                                     'prediction': prediction, 'source_outcome_status': status,
                                     'evaluation': inherited.score(prediction, token, fields['Nf_cycles'])}
                    assert obj == expected_case
                    cases.append(expected_case)
    counts = {'source_rows': 43, 'anonymous_prefixes': fits, 'scheduled_predictions': 258,
              'status_counts': dict(Counter(c['evaluation']['status'] for c in cases))}
    summaries = {arm: inherited.summarize([c for c in cases if c['arm'] == arm]) for arm in ARMS}
    mutations = inp['future_mutations']
    checks = [{'record_id': row['record_id'], 'mutation': name, 'identical_prefix_and_predictions': True} for row in parent for name in mutations]
    isolation = {'checks': checks, 'mutations_checked': len(checks), 'prediction_slots_compared': len(checks) * 6,
                 'non_null_prediction_comparisons': fits * len(mutations) * 6, 'abstention_comparisons': (43 - fits) * len(mutations) * 6,
                 'physical_acquisition_chronology_authenticated': False}
    expected = {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'source_intake_sha256': records.sha(records.INTAKE / 'results/study.json'),
                'parent_comparison_sha256': records.sha(records.PARENT / 'results/study.json'), 'features': features, 'cases': cases,
                'summaries': summaries, 'counts': counts, 'future_isolation': isolation, 'new_measurements': 0, 'untouched_holdout': False,
                'independent_source_transcription_review': False, 'physical_acquisition_chronology_authenticated': False,
                'material_growth_law_identified': False, 'native_predictor_training_or_scoring': False,
                'component_life_or_inspection_limit': False, 'physical_uncertainty_bounds': False, 'operating_authority': 'none'}
    assert study == records.pack(expected)
    return {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'study_sha256': records.sha(records.HERE / 'results/study.json'),
            'counts': counts, 'separate_Decimal_precision': 160, 'fitted_roots_checked': fits, 'exact_integer_roots_checked': exact_roots,
            'linear_predictions_checked': linear, 'log_predictions_checked': logarithmic, 'power_predictions_checked': power,
            'observed_scores_rebuilt': sum(c['evaluation']['status'] == 'OBSERVED_REACH_SCORED' for c in cases),
            'new_primary_model_numeric_or_study_imported': False, 'inherited_independent_score_function_reused': True,
            'primary_future_mutation_inventory_checked_not_reexecuted': True, 'source_provenance_and_written_equations_shared': True,
            'formal_proof_assistant': False, 'independent_physical_source_review': False}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['capture', 'replay'])
    p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--study-sha256', required=True)
    p.add_argument('--audit-sha256')
    args = p.parse_args()
    assert records.sha(records.HERE / 'results/study.json') == args.study_sha256
    obj = verify(records.load(records.HERE / 'results/study.json'), args.freeze_sha256)
    path = records.HERE / 'results/audit.json'
    if args.mode == 'capture':
        records.write(path, obj)
    elif records.sha(path) != args.audit_sha256 or path.read_bytes() != records.encoded(obj):
        raise ValueError('exact audit replay')
    print({'status': 'PASS', 'mode': args.mode, 'sha256': records.sha(path), 'counts': obj['counts']})
