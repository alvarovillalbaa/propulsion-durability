"""Separate lexical source parser,batch searches and centred normal equations."""
from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
import hashlib
from pathlib import Path
import re
import sys
import time
import block_records as record
from block_totals import Aggregate, row_result, SCALE


def independent_process():
    forbidden = {record.HERE/'block_model.py', record.HERE/'study.py'}
    assert all(not getattr(m, '__file__', None) or Path(m.__file__).resolve() not in forbidden for m in list(sys.modules.values())), 'primary model/source imported'


def rational(token):
    negative = token.startswith('-')
    unsigned = token.lstrip('+-')
    whole, dot, fraction = unsigned.partition('.')
    assert whole.isdigit() and (not dot or fraction.isdigit())
    return Q((-1 if negative else 1)*int(whole+fraction), 10**len(fraction))


def parse(raw):
    assert len(raw) <= 1048576 and b'\x00' not in raw
    lines = raw.decode('ascii').splitlines()
    header = lines[0]
    assert len([x for x in header.split(';') if x.strip()]) == 6
    for token in ['Cycles, N [cyc]', 'Max applied ERR, Gmax/Gc [-]', 'Load block number [-]',
                  'Crack mean location, a [mm]', 'Crack growth rate, da/dN [mm/cyc]', '(da/dN_VA)/(da/dN_CA)']:
        assert token in header
    pattern = r'\s*'+r'\s+'.join([r'([+-]?[0-9]+(?:\.[0-9]+)?)']*6)+r'\s*'
    rows, groups, previous, seen = [], [], -1, set()
    for line in lines[1:]:
        if not line.strip():
            continue
        match = re.fullmatch(pattern, line)
        assert match
        numbers = tuple(rational(s) for s in match.groups())
        N, G, block, a, rate, ratio = numbers
        assert N.denominator == block.denominator == 1 and N > previous and block > 0 and G > 0
        assert (a*10000).denominator == 1
        if not rows or block != rows[-1][2]:
            assert block not in seen
            seen.add(block)
            groups.append(len(rows))
        rows.append((int(N), G, int(block), int(a*10000), rate, ratio))
        previous = N
    assert rows
    return rows, list(zip(groups, groups[1:]+[len(rows)], strict=True))


class Batch:
    def __init__(self, rows, counts):
        self.rows, self.counts = rows, counts
        self.N = [r[0] for r in rows]
        self.prefix = [[0] for _ in range(4)]
        for x, G, block, y, rate, ratio in rows:
            for values, increment in zip(self.prefix, [x, y, x*x, x*y], strict=True):
                values.append(values[-1]+increment)

    def solve(self, left, right, current):
        n = right-left+1
        if n < 3:
            return None
        x0, y0 = self.rows[current][0], self.rows[current][3]
        sx, sy, sxx, sxy = [v[right+1]-v[left] for v in self.prefix]
        X, Y = sx-n*x0, sy-n*y0
        XX, XY = sxx-2*x0*sx+n*x0*x0, sxy-x0*sy-y0*sx+n*x0*y0
        determinant = n*XX-X*X
        assert determinant > 0
        slope = Q(n*XY-X*Y, determinant)
        intercept = Q(Y*XX-X*XY, determinant)
        assert n*intercept+X*slope == Y and X*intercept+XX*slope == XY
        self.counts['independent_normal_equations'] += 2
        return slope/10000

    def row(self, i, first, end, window, horizon):
        N = self.N[i]
        cl = bisect_left(self.N, N-window, first, i+1)
        ol = bisect_left(self.N, N-window//2, first, i+1)
        last = bisect_right(self.N, N+window//2, i, end)-1
        target = bisect_left(self.N, N+horizon, i+1, end)
        return [cl, i, ol, last, target if target < end else -1,
            self.solve(cl, i, i), self.solve(ol, last, i)]


def local_rate(rows, cutoff, window):
    admitted = [(r[0], r[2], r[3]) for r in rows if r[0] <= cutoff]
    assert admitted and admitted[-1][0] == cutoff
    assert all(b[0] > a[0] for a, b in zip(admitted, admitted[1:]))
    current_block = admitted[-1][1]
    start = len(admitted)-1
    while start > 0 and admitted[start-1][1] == current_block:
        start -= 1
    points = [(x-cutoff, y-admitted[-1][2]) for x, block, y in admitted[start:] if x >= cutoff-window]
    return direct_rate(points)


def direct_rate(points):
    n = len(points)
    if n < 3:
        return None
    X, Y = sum(x for x, y in points), sum(y for x, y in points)
    XX, XY = sum(x*x for x, y in points), sum(x*y for x, y in points)
    determinant = n*XX-X*X
    assert determinant > 0
    return Q(n*XY-X*Y, 10000*determinant)


def isolation(rows, groups, tape, window, counts):
    answer = []
    for first, end in groups:
        for i in sorted({first, (first+end-1)//2, end-1}):
            if i == len(rows)-1:
                continue
            cutoff, expected = rows[i][0], tape[i][5]
            assert local_rate(rows, cutoff, window) == expected
            for mutation in range(8):
                altered = []
                for raw in rows:
                    item = list(raw)
                    if mutation in (0, 1) and item[0] > cutoff:
                        item[3] += 10000000*(1 if mutation == 0 else -1)
                    elif mutation == 2 and item[0] > cutoff:
                        item[2] += 100000
                    elif mutation == 3:
                        item[4] = 999-17*item[4]
                    elif mutation == 4:
                        item[5] += 999
                    elif mutation == 5:
                        item[1] = Q(0)
                    altered.append(tuple(item))
                if mutation == 6:
                    altered = [r for r in altered if r[0] <= cutoff]+[r for r in reversed(altered) if r[0] > cutoff]
                elif mutation == 7:
                    last = rows[-1]
                    altered.append((last[0]+10, last[1], last[2]+1, last[3]+10000000, Q(1), Q(1)))
                assert altered != rows and local_rate(altered, cutoff, window) == expected
                counts['independent_prefix_invariances'] += 1
            left, right = tape[i][2:4]
            changed = None
            if tape[i][6] is not None and right > i:
                points = [(rows[k][0]-cutoff, rows[k][3]+(10000000 if k > i else 0)) for k in range(left, right+1)]
                changed = direct_rate(points) != tape[i][6]
                assert changed
                counts['independent_centred_future_controls'] += 1
            answer.append([i, cutoff, expected, 8, right-i, changed])
    return answer


def verify(report, tapes, protocol, pin):
    independent_process()
    assert protocol['score_grid_denominator'] == SCALE
    intake, manifests = record.manifests()
    assert report['status'] == 'PASS' and report['version'] == record.VERSION and report['freeze_sha256'] == pin
    assert report['source_binding_sha256'] == record.sha(record.HERE/'source-binding.json') and report['acquisition_sha256'] == record.sha(record.HERE/'source/acquisition.json')
    assert report['units'] == {'cycles': 'cycle', 'coordinate': 'mm', 'growth_rate': 'mm/cycle', 'normalized_G': '1', 'squared_error': 'mm2'}
    assert report['limits'] == protocol['limits'] and report['new_physical_measurements'] == 0 and report['protected_holdout'] is False
    assert report['physical_material_law_identified'] is report['native_predictor_admitted'] is False and report['operating_authority'] == 'none'
    assert len(report['records']) == len(tapes) == len(manifests) == 2
    counts, summary = Counter(), Counter()
    began = time.monotonic()
    for given, tape, item, source_admission in zip(report['records'], tapes, manifests, intake['numeric_histories'], strict=True):
        path = record.HERE/'source'/item['local']
        rows, groups = parse(path.read_bytes())
        assert given['record_id'] == tape['record_id'] == item['local'] and given['raw_sha256'] == record.sha(path)
        assert len(rows) == len(tape['rows']) == given['source_rows'] == source_admission['rows']
        assert source_admission['numeric_cells'] == 6*len(rows) and source_admission['source_block_ids'] == [rows[first][2] for first, end in groups]
        assert source_admission['first_N'] == rows[0][0] and source_admission['last_N'] == rows[-1][0]
        assert source_admission['negative_coordinate_values'] == sum(r[3] < 0 for r in rows)
        assert source_admission['negative_published_rates'] == sum(r[4] < 0 for r in rows)
        assert source_admission['nonmonotone_coordinate_steps'] == sum(b[3] < a[3] for a, b in zip(rows, rows[1:]))
        counts['independent_numeric_source_cells'] += 6*len(rows)
        engine, total, parts, fingerprint, numeric, proof = Batch(rows, counts), Aggregate(), [], hashlib.sha256(), hashlib.sha256(), []
        for first, end in groups:
            current = Aggregate()
            G = rows[first][1]
            assert all(row[1] == G for row in rows[first:end])
            for i in range(first, end):
                rebuilt = engine.row(i, first, end, protocol['window_cycles'], protocol['future_horizon_cycles'])
                supplied = tape['rows'][i]
                assert len(supplied) == 7 and all(type(v) is int for v in supplied[:5])
                assert supplied == record.pack(rebuilt), ('row proof', i)
                proof.append(rebuilt)
                result = row_result(rows, i, rebuilt, first, end, protocol)
                total.push(result)
                current.push(result)
                fingerprint.update(record.encoded({'N': rows[i][0], 'block': rows[i][2], 'coordinate_1e4mm': rows[i][3]}))
                numeric.update(record.encoded([rows[i][0], rows[i][1], rows[i][2], Q(rows[i][3], 10000), rows[i][4], rows[i][5]]))
                counts['independent_forecast_arm_slots'] += 4
                summary['source_rows'] += 1
                summary['scheduled_arm_rows'] += 4
            parts.append({'block_id': rows[first][2], 'first_row': first, 'last_row': end-1, 'first_N': rows[first][0], 'last_N': rows[end-1][0],
                'reported_Gmax_Gc': G, **current.result()})
            summary['source_blocks'] += 1
        observed = isolation(rows, groups, proof, protocol['window_cycles'], counts)
        assert tape['isolation'] == record.pack(observed)
        summary['registered_prefix_cutoffs'] += len(observed)
        summary['prefix_mutation_invariances'] += sum(v[3] for v in observed)
        summary['centred_future_dependence_controls'] += sum(v[5] is True for v in observed)
        summary['centred_no_future_controls'] += sum(v[5] is None for v in observed)
        expected = {'record_id': item['local'], 'raw_sha256': record.sha(path), 'causal_observation_sha256': fingerprint.hexdigest(),
            'source_numeric_sha256': numeric.hexdigest(), 'source_rows': len(rows), 'blocks': parts, 'total': total.result()}
        assert given == record.pack(expected), 'complete scores/coverage/source view'
        assert time.monotonic()-began < protocol['phase_wall_seconds'], 'audit phase cap'
        print({'independent_record': item['local'], 'rows': len(rows)}, flush=True)
    assert dict(summary) == report['counts']
    raw = record.encoded(tapes)
    assert record.digest(raw) == report['tape_sha256'] and len(raw) == report['tape_bytes']
    independent_process()
    return dict(counts)
