"""Shared exact score bookkeeping/serialization; not an independent estimator."""
from collections import Counter
from fractions import Fraction as Q

ARMS = ['persistence', 'causal', 'centred_retrospective', 'source_retrospective']
SCALE = 10**12


class Score:
    def __init__(self):
        self.count = 0
        self.bias, self.absolute, self.square = [0, 0], [0, 0], [0, 0]

    def push(self, error):
        self.count += 1
        for total, value in [(self.bias, error), (self.absolute, abs(error)), (self.square, error*error)]:
            total[0] += value.numerator*SCALE//value.denominator
            total[1] += -((-value.numerator*SCALE)//value.denominator)

    def result(self):
        def values(total, mean=False):
            return [Q(v, SCALE*(self.count if mean else 1)) for v in total]
        return {'count': self.count, 'signed_error_sum_mm': values(self.bias), 'absolute_error_sum_mm': values(self.absolute),
            'squared_error_sum_mm2': values(self.square), 'mean_signed_error_mm': values(self.bias, True) if self.count else None,
            'mean_absolute_error_mm': values(self.absolute, True) if self.count else None,
            'mean_squared_error_mm2': values(self.square, True) if self.count else None}


def row_result(rows, i, proof, first, end, protocol):
    cl, cr, ol, last, target, causal, centred = proof
    N, G, block, y, source_rate, ratio = rows[i]
    assert cl <= cr == i and ol <= i <= last and (target == -1 or i < target < end)
    rates = [Q(0), causal, centred, source_rate]
    mature = N-rows[first][0] >= protocol['window_cycles']
    status = 'OBSERVED_TARGET' if target >= 0 else ('SOURCE_END_BEFORE_HORIZON' if end == len(rows) else 'BLOCK_END_BEFORE_HORIZON')
    horizon = rows[target][0]-N if target >= 0 else None
    if horizon is not None:
        assert horizon >= protocol['future_horizon_cycles'] and (target == i+1 or rows[target-1][0] < N+protocol['future_horizon_cycles'])
    errors = [(Q(y-rows[target][3], 10000)+rate*horizon) if target >= 0 and rate is not None else None for rate in rates]
    return {'N': N, 'block': block, 'coordinate_mm': Q(y, 10000), 'mature': mature, 'target_status': status,
        'target_index': target, 'actual_horizon_cycles': horizon, 'rates': rates, 'errors_mm': errors,
        'causal_points': i-cl+1, 'causal_span_cycles': N-rows[cl][0],
        'centred_points': last-ol+1, 'centred_future_points': last-i, 'centred_lookahead_cycles': rows[last][0]-N}


class Aggregate:
    def __init__(self):
        self.counts = Counter()
        self.scored = {(population, stratum, arm): Score() for population in ['all_available', 'common_causal_support']
            for stratum in ['all', 'partial', 'mature'] for arm in ARMS}
        self.max_lookahead = self.max_horizon = 0

    def push(self, row):
        c = self.counts
        c['source_rows'] += 1
        c[row['target_status']] += 1
        c['mature_rows' if row['mature'] else 'partial_rows'] += 1
        c['centred_rows_using_future'] += row['centred_future_points'] > 0
        c['centred_rows_without_future'] += row['centred_future_points'] == 0
        self.max_lookahead = max(self.max_lookahead, row['centred_lookahead_cycles'])
        self.max_horizon = max(self.max_horizon, row['actual_horizon_cycles'] or 0)
        for arm, rate, error in zip(ARMS, row['rates'], row['errors_mm'], strict=True):
            c[arm+'_available'] += rate is not None
            c[arm+'_undefined'] += rate is None
            c[arm+'_negative_rate'] += rate is not None and rate < 0
            c[arm+'_scored'] += error is not None
            if error is None:
                continue
            for stratum in ['all', 'mature' if row['mature'] else 'partial']:
                self.scored['all_available', stratum, arm].push(error)
                if row['rates'][1] is not None:
                    self.scored['common_causal_support', stratum, arm].push(error)

    def result(self):
        scores = [{'population': p, 'stratum': s, 'arm': a, **score.result()} for (p, s, a), score in sorted(self.scored.items())]
        for stratum in ['all', 'partial', 'mature']:
            left, right = [self.scored['common_causal_support', stratum, a].count for a in ['persistence', 'causal']]
            assert left == right
        return {'counts': dict(sorted(self.counts.items())), 'scores': scores,
            'maximum_centred_lookahead_cycles': self.max_lookahead, 'maximum_actual_forecast_horizon_cycles': self.max_horizon}
