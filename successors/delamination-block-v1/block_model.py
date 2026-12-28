"""Integer moment streaming rates and explicitly retrospective controls."""
from collections import deque
from fractions import Fraction as Q
import re

LABELS = ('Cycles, N [cyc]', 'Max applied ERR, Gmax/Gc [-]', 'Load block number [-]',
    'Crack mean location, a [mm]', 'Crack growth rate, da/dN [mm/cyc]',
    'Crack growth rate normalised wrt. CA data, (da/dN_VA)/(da/dN_CA)')


def parse(raw):
    assert len(raw) <= 1048576
    lines = raw.decode('ascii').splitlines()
    assert tuple(s.strip() for s in lines[0].split(';') if s.strip()) == LABELS
    answer, seen, current, previous = [], set(), None, -1
    for line in lines[1:]:
        if not line.strip():
            continue
        tokens = line.split()
        assert len(tokens) == 6 and all(re.fullmatch(r'[+-]?\d+(?:\.\d+)?', s) for s in tokens)
        values = tuple(Q(s) for s in tokens)
        N, G, block, a, rate, ratio = values
        assert N.denominator == block.denominator == 1 and N > previous and G > 0 and block > 0
        y = a*10000
        assert y.denominator == 1, 'source decimal representation'
        if block != current:
            assert block not in seen
            seen.add(block)
            current = block
        answer.append((int(N), G, int(block), int(y), rate, ratio))
        previous = N
    assert answer
    return answer


def blocks(rows):
    start = 0
    for i in range(1, len(rows)+1):
        if i == len(rows) or rows[i][2] != rows[start][2]:
            yield start, i
            start = i


class Moments:
    def __init__(self):
        self.n = self.x = self.y = self.xx = self.xy = 0

    def change(self, x, y, sign):
        self.n += sign
        self.x += sign*x
        self.y += sign*y
        self.xx += sign*x*x
        self.xy += sign*x*y

    def slope(self):
        if self.n < 3:
            return None
        denominator = self.n*self.xx-self.x*self.x
        assert denominator > 0
        return Q(self.n*self.xy-self.x*self.y, 10000*denominator)


class Online:
    """Receives only currently observed N,block,coordinate; no future fields."""
    def __init__(self, window=2000):
        assert type(window) is int and window > 0 and window % 2 == 0
        self.window, self.queue, self.moments = window, deque(), Moments()
        self.block, self.start, self.previous, self.index = None, None, -1, -1
        self.seen = set()

    def push(self, observation):
        assert set(observation) == {'N', 'block', 'coordinate_1e4mm'}
        N, block, y = [observation[k] for k in ['N', 'block', 'coordinate_1e4mm']]
        assert all(type(v) is int for v in (N, block, y)) and N > self.previous and block > 0
        if block != self.block:
            assert block not in self.seen
            self.seen.add(block)
            self.block, self.start, self.queue, self.moments = block, N, deque(), Moments()
        self.index += 1
        self.previous = N
        self.queue.append((self.index, N, y))
        self.moments.change(N, y, 1)
        while self.queue[0][1] < N-self.window:
            _, x, value = self.queue.popleft()
            self.moments.change(x, value, -1)
        return self.queue[0][0], self.index

    def rate(self):
        return self.moments.slope()

    def mature(self):
        return self.previous-self.start >= self.window


def observation(row):
    return {'N': row[0], 'block': row[2], 'coordinate_1e4mm': row[3]}


def prefix_rate(rows, cutoff, window):
    state = Online(window)
    for row in rows:
        if row[0] <= cutoff:
            state.push(observation(row))
    assert state.previous == cutoff
    return state.rate()


def calculate(rows, window, horizon):
    assert window > 0 and window % 2 == 0 and horizon > 0
    online = Online(window)
    answer = []
    for first, end in blocks(rows):
        left = right = target = first
        moments = Moments()
        for i in range(first, end):
            N = rows[i][0]
            cl, cr = online.push(observation(rows[i]))
            while right < end and rows[right][0] <= N+window//2:
                moments.change(rows[right][0], rows[right][3], 1)
                right += 1
            while rows[left][0] < N-window//2:
                moments.change(rows[left][0], rows[left][3], -1)
                left += 1
            target = max(target, i+1)
            while target < end and rows[target][0] < N+horizon:
                target += 1
            answer.append([cl, cr, left, right-1, target if target < end else -1, online.rate(), moments.slope()])
    assert len(answer) == len(rows)
    return answer


MUTATIONS = ('future-coordinate-plus', 'future-coordinate-minus', 'future-block', 'all-source-rate',
    'all-normalized-ratio', 'all-unused-G', 'reverse-future-order', 'append-future')


def altered(rows, cutoff, kind):
    if kind == 'reverse-future-order':
        return [r for r in rows if r[0] <= cutoff]+list(reversed([r for r in rows if r[0] > cutoff]))
    if kind == 'append-future':
        last = rows[-1]
        return rows+[(last[0]+10, last[1], last[2]+1, last[3]+10000000, Q(1), Q(1))]
    result = []
    for raw in rows:
        r = list(raw)
        if kind == 'future-coordinate-plus' and r[0] > cutoff:
            r[3] += 10000000
        elif kind == 'future-coordinate-minus' and r[0] > cutoff:
            r[3] -= 10000000
        elif kind == 'future-block' and r[0] > cutoff:
            r[2] += 100000
        elif kind == 'all-source-rate':
            r[4] = -17*r[4]+999
        elif kind == 'all-normalized-ratio':
            r[5] += 999
        elif kind == 'all-unused-G':
            r[1] = Q(0)
        result.append(tuple(r))
    assert result != rows
    return result


def isolation(rows, tape, window):
    result = []
    for first, end in blocks(rows):
        for i in sorted({first, (first+end-1)//2, end-1}):
            if i == len(rows)-1:
                continue
            cutoff = rows[i][0]
            baseline = tape[i][5]
            assert prefix_rate(rows, cutoff, window) == baseline
            for name in MUTATIONS:
                assert prefix_rate(altered(rows, cutoff, name), cutoff, window) == baseline, name
            left, right = tape[i][2:4]
            changed = None
            if tape[i][6] is not None and right > i:
                moments = Moments()
                for k in range(left, right+1):
                    moments.change(rows[k][0], rows[k][3]+(10000000 if k > i else 0), 1)
                changed = moments.slope() != tape[i][6]
                assert changed, 'centred future-dependence control'
            result.append([i, cutoff, baseline, len(MUTATIONS), right-i, changed])
    return result
