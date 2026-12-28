"""Anonymous three-event comparison; only the surface coordinate is modeled."""
from fractions import Fraction as Q
import re
import numeric

ARMS = ['last_interval_linear', 'last_interval_log', 'three_event_power']
TARGETS = ['1', '5/2']


def prefix(row):
    cells = [row['source_fields'][k] for k in ['N_at_0.1mm', 'N_at_0.2mm', 'N_at_0.5mm']]
    if any(c['status'] != 'REPORTED_VALUE' for c in cells):
        return None
    obj = {'schema': 'surface-power-prefix/1', 'units': {'surface_coordinate': 'mm', 'cycles': 'cycle'},
           'events': [{'surface_c_mm_exact': c, 'cycles_exact': v['value_exact']} for c, v in zip(['1/10', '1/5', '1/2'], cells, strict=True)]}
    check_prefix(obj)
    return obj


def check_prefix(obj):
    if not isinstance(obj, dict) or set(obj) != {'schema', 'units', 'events'} or obj['schema'] != 'surface-power-prefix/1':
        raise ValueError('strict anonymous prefix')
    if obj['units'] != {'surface_coordinate': 'mm', 'cycles': 'cycle'} or not isinstance(obj['events'], list) or len(obj['events']) != 3:
        raise ValueError('prefix units/events')
    ns = []
    for event, c in zip(obj['events'], ['1/10', '1/5', '1/2'], strict=True):
        if set(event) != {'surface_c_mm_exact', 'cycles_exact'} or event['surface_c_mm_exact'] != c:
            raise ValueError('fixed known surface coordinates')
        n = event['cycles_exact']
        if not isinstance(n, str) or not re.fullmatch(r'(?:0|[1-9][0-9]*)', n):
            raise ValueError('integer observed cycles')
        ns.append(Q(n))
    if not ns[0] < ns[1] < ns[2]:
        raise ValueError('strict event chronology')
    return ns


def fit(obj):
    n1, n2, n3 = check_prefix(obj)
    timing = (n3 - n2) / (n2 - n1)
    lo, hi = numeric.root(timing)
    if hi - lo > Q(1, 2**90):
        raise ValueError('root width gate')
    return {'timing_ratio_exact': timing, 's_interval': [lo, hi], 'surface_power_exponent_interval': [1 - hi, 1 - lo],
            'exact_integer_root': lo == hi and lo.denominator == 1, 'material_Paris_exponent_identified': False}


def predict(obj, arm, target, fitted=None):
    n1, n2, n3 = check_prefix(obj)
    if arm not in ARMS or target not in TARGETS:
        raise ValueError('registered arm/target')
    if arm == ARMS[0]:
        s = [Q(1), Q(1)]
    elif arm == ARMS[1]:
        s = [Q(0), Q(0)]
    else:
        s = (fit(obj) if fitted is None else fitted)['s_interval']
    z = Q(target) * 10
    lo = numeric.ratio(s[0], 5, z, 2, 5)[0]
    hi = numeric.ratio(s[1], 5, z, 2, 5)[1]
    elapsed = [(n3 - n2) * lo, (n3 - n2) * hi]
    if not 0 < elapsed[0] <= elapsed[1] or elapsed[1] - elapsed[0] > Q(1, 10**18):
        raise ValueError('prediction positivity/width gate')
    return {'cutoff_cycles_exact': str(n3), 'elapsed_cycles': list(map(str, elapsed)), 'reach_cycles': [str(n3 + x) for x in elapsed]}


def evaluate(prediction, outcome, life):
    result = {'status': 'MISSING_PREFIX', 'observed_elapsed_cycles_exact': None, 'error_cycles': None,
              'elapsed_relative_absolute_error': None, 'total_relative_absolute_error': None,
              'elapsed_diagnostic': 'NOT_SCORED', 'total_diagnostic': 'NOT_SCORED', 'fracture_order': 'NOT_APPLICABLE'}
    if prediction is None:
        return result
    result['status'] = {'REPORTED_VALUE': 'OBSERVED_REACH_SCORED', 'FAILED_BEFORE_REACH': 'FRACTURE_BEFORE_REACH_UNSCORED',
                        'MEASUREMENT_LOST': 'MEASUREMENT_LOST_UNSCORED', 'NOT_REPORTED': 'NOT_REPORTED_UNSCORED'}[outcome['status']]
    lo, hi = map(Q, prediction['reach_cycles'])
    if outcome['status'] == 'REPORTED_VALUE':
        actual = Q(outcome['value_exact'])
        remaining = actual - Q(prediction['cutoff_cycles_exact'])
        if remaining <= 0:
            raise ValueError('future target chronology')
        errors = [lo - actual, hi - actual]
        absolute = [Q(0) if errors[0] <= 0 <= errors[1] else min(map(abs, errors)), max(map(abs, errors))]
        rel = [e / remaining for e in absolute]
        total = [e / actual for e in absolute]
        def label(box):
            return 'WITHIN_10_PERCENT' if box[1] <= Q(1, 10) else 'OUTSIDE_10_PERCENT' if box[0] > Q(1, 10) else 'UNRESOLVED'
        result.update(observed_elapsed_cycles_exact=str(remaining), error_cycles=list(map(str, errors)),
                      elapsed_relative_absolute_error=list(map(str, rel)), total_relative_absolute_error=list(map(str, total)),
                      elapsed_diagnostic=label(rel), total_diagnostic=label(total))
    elif outcome['status'] == 'FAILED_BEFORE_REACH':
        if life['status'] != 'REPORTED_VALUE':
            raise ValueError('failure comparison needs reported life')
        nf = Q(life['value_exact'])
        result['fracture_order'] = 'BEFORE_REPORTED_FRACTURE_CONFLICT' if hi < nf else 'AFTER_REPORTED_FRACTURE_UNSCORED' if lo > nf else 'SAME_PRINTED_CYCLE_UNRESOLVED' if lo == hi == nf else 'NUMERIC_ORDER_UNRESOLVED'
    return result
