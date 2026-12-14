"""Reconstruct the reading intervals and verify least worst errors pairwise."""

from fractions import Fraction as Q
from itertools import product


def exact_bounds(trace, a, b):
    assert trace[0][0] <= a <= b <= trace[-1][0]
    intersections = []
    for (x0, y0), (x1, y1) in zip(trace, trace[1:]):
        left, right = max(a, x0), min(b, x1)
        if left <= right:
            for x in (left, right):
                intersections.append(((x1-x)*y0+(x-x0)*y1)/(x1-x0))
    return min(intersections), max(intersections)


def check_closest(intervals, claim):
    radius = max([Q(0), *((a-d)/2 for (a, _), (_, d) in product(intervals, repeat=2))])
    witness = Q(claim['common_prediction_mm'])
    attained = max(max(Q(0), lo-witness, witness-hi) for lo, hi in intervals)
    assert radius == Q(claim['minimum_worst_mm']) == attained
    assert Q(claim['largest_lower_mm']) == max(a for a, _ in intervals)
    assert Q(claim['smallest_upper_mm']) == min(b for _, b in intervals)


def audit(protocol, records, result):
    assert records['pdf_sha256'] == protocol['source']['sha256']
    assert set(records['page_svg_sha256']) == {'10', '12'}
    assert all(len(x) == 64 and int(x, 16) >= 0 for x in records['page_svg_sha256'].values())
    counts = {'stored_traces': 0, 'vertices': 0, 'reading_intervals': 0, 'optimality_checks': 0}
    mm = Q(protocol['y_reading_allowance_mm'])
    readings = {}
    for panel in protocol['panels']:
        for spec in panel['series']:
            key = spec['group']
            g = result['groups'][key]
            traces = [[(Q(x), Q(y)) for x, y in trace] for trace in records['curves'][key]]
            assert len(traces) == g['curves'] == spec['count'] and g['panel'] == panel['figure']
            assert set(g['queries']) == set(map(str, spec['query_cycles']))
            assert all(len(t) >= protocol['minimum_vertices'] and
                       all(b[0] > a[0] for a, b in zip(t, t[1:])) for t in traces)
            counts['stored_traces'] += len(traces)
            counts['vertices'] += sum(map(len, traces))
            readings[key] = {}
            for at in spec['query_cycles']:
                stored = g['queries'][str(at)]
                points = [exact_bounds(trace, at, at)[0] for trace in traces]
                assert points[0] > max(points[1:]) and points == list(map(Q, stored['point_readings_mm']))
                readings[key][at] = points
                assert set(stored['clock_allowances']) == set(map(str, protocol['cycle_reading_allowances']))
                for delta in protocol['cycle_reading_allowances']:
                    clips = [exact_bounds(trace, at-delta, at+delta) for trace in traces]
                    ranges = [(a-mm, b+mm) for a, b in clips]
                    claim = stored['clock_allowances'][str(delta)]
                    assert ranges == [tuple(map(Q, x)) for x in claim['reading_intervals_mm']]
                    check_closest(ranges, claim['all'])
                    check_closest(ranges[1:], claim['after_first'])
                    counts['reading_intervals'] += len(ranges)
                    counts['optimality_checks'] += 2
    a, b = readings['CM-200'], readings['CM-200-replot']
    red = max(abs(x-y) for j in a for x, y in zip(a[j], b[j], strict=True))
    assert red == Q(result['largest_red_replot_difference_mm']) < Q(protocol['maximum_replot_disagreement_mm'])
    assert result['unique_source_curves'] == len(a[next(iter(a))])+len(records['curves']['CM-100-b']) == 14
    return {'status': 'PASS', 'freeze_sha256': result['freeze_sha256'], **counts,
            'bounds': 'independent affine-segment clipping and pairwise intersection lower bound'}
