"""Use prefix observations to update a two-rate response without looking ahead."""

from fractions import Fraction as Q


def growth(elapsed, early, late, switch):
    return early * min(elapsed, switch) + late * max(elapsed - switch, 0)


def fit_prefix(prefix, response):
    x = [response(elapsed) for elapsed, _ in prefix]
    time_energy = sum(t*t for t, _ in prefix)
    response_energy = sum(value**2 for value in x)
    slope = max(Q(0), Q(sum(t*y for t, y in prefix), time_energy))
    cross = sum(value * y for value, (_, y) in zip(x, prefix, strict=True))
    gain = max(Q(0), Q(cross, response_energy)) if response_energy else Q(1)
    return slope, gain, bool(response_energy)


def residuals(observations, response, latest, slope, gain):
    s, coordinate = latest
    offset = response(s)
    mixed_gain = (1 + gain) / 2
    for t, measured in observations:
        f = response(t)
        change = f - offset
        origin_error = f - measured
        anchor_error = coordinate - measured
        yield (origin_error, anchor_error, anchor_error + change, anchor_error + slope * (t - s),
               anchor_error + gain * change, anchor_error + mixed_gain * change)


def score(block, card, cutoff, switch, arms):
    prefix = [(t, y) for t, y in block.points if t <= cutoff]
    test = [(t, y) for t, y in block.points if t > cutoff]
    identity = {'block': block.number, 'first_row': block.first_row, 'load': block.load,
                'prefix_rows': len(prefix), 'scored_rows': len(test)}
    if not prefix or not test:
        return {**identity, 'status': 'no_prefix_observation' if not prefix else 'no_later_coordinate'}
    early, late = map(Q, card['transients'][f'split_{switch}']['rates'])

    def response(t):
        return growth(t, early, late, switch)

    slope, gain, identifiable = fit_prefix(prefix, response)
    latest = prefix[-1]
    columns = zip(*residuals(test, response, latest, slope, gain), strict=True)
    errors = {}
    for name, values in zip(arms, columns, strict=True):
        errors[name] = {'MAE_mm': Q(sum(map(abs, values)), 10000 * len(values)),
                        'max_mm': Q(max(map(abs, values)), 10000), 'final_signed_mm': Q(values[-1], 10000)}
    return {**identity, 'status': 'scored', 'update_elapsed': latest[0], 'reanchor_increment_mm': Q(latest[1], 10000),
            'prefix_local_rate_mm_per_cycle': slope / 10000, 'prefix_gain': gain, 'gain_identifiable': identifiable,
            'beyond_training_span': sum(t > card['training_last_elapsed'] for t, _ in test), 'errors': errors}


def summarize(blocks, arms):
    eligible = [block for block in blocks if block['status'] == 'scored']
    if not eligible:
        return {}
    rows = sum(block['scored_rows'] for block in eligible)
    return {name: {
        'block_mean_MAE_mm': sum(b['errors'][name]['MAE_mm'] for b in eligible) / len(eligible),
        'row_mean_MAE_mm': sum(b['scored_rows'] * b['errors'][name]['MAE_mm'] for b in eligible) / rows,
        'maximum_abs_mm': max(b['errors'][name]['max_mm'] for b in eligible),
        'blocks_beating_reanchored': sum(b['errors'][name]['MAE_mm'] < b['errors']['reanchored']['MAE_mm']
                                       for b in eligible),
    } for name in arms}
