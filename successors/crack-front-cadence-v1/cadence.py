"""Matched-age contrasts and causal forecast assembly."""

from fractions import Fraction as Q


def require(ok, message):
    if not ok:
        raise ValueError(message)


def forecast(donor_issue, donor_query, correction, mean_advance):
    """Predict from archived donor ordinates and target issue corrections only."""
    spatial = [a + c for a, c in zip(donor_query, correction, strict=True)]
    uniform = [a + c + mean_advance for a, c in zip(donor_issue, correction, strict=True)]
    return spatial, uniform


def minus(a, b):
    return [a[0] - b[1], a[1] - b[0]]


def average(values):
    return [sum(bound[i] for bound in values) / len(values) for i in range(2)]


def signs(bands):
    lower = sum(hi < 0 for _, hi in bands)
    higher = sum(lo > 0 for lo, _ in bands)
    return {'lower': lower, 'higher': higher, 'unresolved_or_tied': len(bands) - lower - higher}


def age_contrast(near, far, radius):
    require(near['query_cycle'] == far['query_cycle'] and near['issue_cycle'] > far['issue_cycle'],
            'same target checkpoint with older issue in the second arm')
    one = near['spatial']['width_MAE_mm']
    three = far['spatial']['width_MAE_mm']
    nominal = minus(three, one)
    possible_near = [max(Q(0), one[0] - radius), one[1] + radius]
    possible_far = [max(Q(0), three[0] - radius), three[1] + radius]
    return {'query_cycle': near['query_cycle'], 'age_difference_mm': nominal,
            'age_difference_with_reading_error_mm': minus(possible_far, possible_near)}


def summary(rows):
    nominal = [row['nominal_spatial_minus_uniform_mm'] for row in rows]
    robust = [row['bounded_spatial_minus_uniform_mm'] for row in rows]
    return {
        'cases': len(rows),
        'elapsed_cycles': [min(r['elapsed_cycles'] for r in rows), max(r['elapsed_cycles'] for r in rows)],
        'crossing_load_change': sum(r['phase_change'] for r in rows),
        'spatial_width_MAE_mm': average([r['spatial']['width_MAE_mm'] for r in rows]),
        'uniform_width_MAE_mm': average([r['uniform']['width_MAE_mm'] for r in rows]),
        'spatial_mean_abs_leading_error_mm': sum(abs(r['spatial']['signed_leading_error_mm']) for r in rows)
        / len(rows),
        'spatial_maximum_leading_underprediction_mm': max(
            Q(0), -min(r['spatial']['signed_leading_error_mm'] for r in rows)),
        'nominal_spatial_minus_uniform_mm': average(nominal),
        'bounded_spatial_minus_uniform_mm': average(robust),
        'nominal_contrast_counts': signs(nominal), 'bounded_contrast_counts': signs(robust),
    }


def matched_age(rows, horizons, endpoints, radius):
    by_h = {h: {r['query_cycle']: r for r in rows if r['horizon'] == h} for h in horizons}
    common = sorted(set.intersection(*(set(q) for q in by_h.values())))
    near, far = endpoints
    deltas = [age_contrast(by_h[near][query], by_h[far][query], radius) for query in common]
    require(deltas, 'nonempty common-destination cohort')
    point = [d['age_difference_mm'] for d in deltas]
    enclosure = [d['age_difference_with_reading_error_mm'] for d in deltas]
    return {
        'by_horizon': {str(h): summary([by_h[h][query] for query in common]) for h in horizons},
        'common_queries': common, 'matched_differences': deltas,
        'nominal_far_minus_near_mm': average(point),
        'bounded_far_minus_near_mm': average(enclosure),
        'nominal_age_counts': signs(point),
        'bounded_age_counts': signs(enclosure),
    }
