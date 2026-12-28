"""Read the published vector traces and test the repeat-transition invariant."""

import argparse
from bisect import bisect_left
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
NUMBER = r'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?'
VECTOR = re.compile(rf'[ML]\s+({NUMBER})\s+({NUMBER})')
PATH = re.compile(rf'M\s+{NUMBER}\s+{NUMBER}(?:\s+L\s+{NUMBER}\s+{NUMBER})*\s*')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def serialize(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'), default=str, allow_nan=False)+'\n').encode()


def parse_points(path):
    if PATH.fullmatch(path):
        return [(Q(x), Q(y)) for x, y in VECTOR.findall(path)]
    return []


def transform(matrix):
    a, b, c, d, x0, y0 = map(Q, re.findall(NUMBER, matrix))
    require(a > 0 and b == c == 0 and d == -a, 'expected axis-aligned PDF transform')
    return a, x0, y0


def read_panel(svg, panel, minimum_vertices, x_tolerance):
    origin = panel['axis_origin_matrix']
    scale, x_translate, y_translate = transform(origin)
    x_zero, x_end, y_zero_local, y_ref_translate, y_ref_local = (
        Q(panel[key]) for key in ('x_zero', 'x_end', 'y_zero_local', 'y_ref_translate', 'y_ref_local'))
    x_scale = panel['x_end_cycles']/(x_end-x_zero)
    y_zero = y_translate-scale*y_zero_local
    y_ref = y_ref_translate-scale*y_ref_local
    y_scale = panel['y_ref_mm']/(y_zero-y_ref)
    picks = {row['stroke']: [] for row in panel['series']}
    axis_found = ref_found = False
    for path in ElementTree.fromstring(svg).iter('{http://www.w3.org/2000/svg}path'):
        plane = path.get('transform', '')
        color = path.get('stroke')
        if plane == origin:
            points = parse_points(path.get('d', ''))
            if points == [(x_zero, y_zero_local), (x_end, y_zero_local)]:
                axis_found = True
            if color in picks and len(points) >= minimum_vertices:
                series = [((x-x_zero)*x_scale, (y-y_zero_local)*scale*y_scale) for x, y in points]
                require(abs(series[0][0]) <= x_tolerance and abs(series[0][1]) < Q('0.001') and
                        all(b[0] > a[0] for a, b in zip(series, series[1:])), 'ordered origin-aligned plot trace')
                picks[color].append(series)
        elif color == 'rgb(14.901733%, 14.901733%, 14.901733%)' and plane.startswith('matrix('):
            terms = list(map(Q, re.findall(NUMBER, plane)))
            if len(terms) == 6 and terms == [scale, 0, 0, -scale, x_translate, y_ref_translate]:
                points = parse_points(path.get('d', ''))
                if len(points) == 2 and points[0] == (x_zero, y_ref_local) and points[1][1] == y_ref_local:
                    ref_found = True
    require(axis_found and ref_found, 'verified x frame and labelled y reference tick')
    groups = {}
    for spec in panel['series']:
        traces = picks[spec['stroke']]
        require(len(traces) == spec['count'] and
                all(abs(trace[-1][0]-spec['last_nominal_sample_cycles']) <= x_tolerance for trace in traces),
                'all plotted series have the registered endpoint support')
        groups[spec['group']] = traces
    return groups


def parse_pdf(source, protocol):
    curves, page_sha = {}, {}
    with TemporaryDirectory(prefix='ae05-svg-') as directory:
        for panel in protocol['panels']:
            page = str(panel['pdf_page'])
            file = Path(directory) / f'page-{page}.svg'
            subprocess.run(['pdftocairo', '-f', page, '-l', page, '-svg', str(source), str(file)],
                           check=True, capture_output=True, timeout=45)
            require(0 < file.stat().st_size < 24*1024**2, 'bounded one-page SVG')
            data = file.read_bytes()
            page_sha[page] = sha256(data).hexdigest()
            curves.update(read_panel(data, panel, protocol['minimum_vertices'], Q(protocol['x_encoding_tolerance_cycles'])))
            file.unlink()
    return {'pdf_sha256': digest(source), 'page_svg_sha256': page_sha, 'curves': curves}


def interpolate(trace, query):
    xs = [t for t, _ in trace]
    require(xs[0] <= query <= xs[-1], 'within plotted support')
    i = bisect_left(xs, query)
    x, y = trace[i]
    if x == query:
        return y
    a, b = trace[i-1]
    return b+(y-b)*(query-a)/(x-a)


def reading_interval(trace, query, allowance_cycles, allowance_mm):
    low, high = query-allowance_cycles, query+allowance_cycles
    inside = [y for x, y in trace if low < x < high]
    values = [interpolate(trace, low), *inside, interpolate(trace, high)]
    return min(values)-allowance_mm, max(values)+allowance_mm


def minimax(intervals):
    lo, hi = max(a for a, _ in intervals), min(b for _, b in intervals)
    radius = max(Q(0), (lo-hi)/2)
    return {'minimum_worst_mm': radius, 'common_prediction_mm': (lo+hi)/2,
            'largest_lower_mm': lo, 'smallest_upper_mm': hi}


def analyze(p, pin, extracted):
    result = {}
    allowance_mm = Q(p['y_reading_allowance_mm'])
    for panel in p['panels']:
        for spec in panel['series']:
            group = spec['group']
            curves = extracted['curves'][group]
            by_time = {}
            for t in spec['query_cycles']:
                samples = [interpolate(trace, t) for trace in curves]
                require(samples[0] > max(samples[1:]), 'identified uniquely highest first block')
                rates = {}
                for allowance in p['cycle_reading_allowances']:
                    ranges = [reading_interval(trace, t, allowance, allowance_mm) for trace in curves]
                    rates[str(allowance)] = {'reading_intervals_mm': ranges,
                                             'all': minimax(ranges), 'after_first': minimax(ranges[1:])}
                by_time[str(t)] = {'point_readings_mm': samples, 'clock_allowances': rates}
            result[group] = {'panel': panel['figure'], 'curves': len(curves), 'queries': by_time}
    red, repeated = [result[k]['queries'] for k in ('CM-200', 'CM-200-replot')]
    layout_difference = max(abs(a-b) for t in red for a, b in
                            zip(red[t]['point_readings_mm'], repeated[t]['point_readings_mm'], strict=True))
    require(layout_difference < Q(p['maximum_replot_disagreement_mm']), 'repeated red vector traces agree')
    return {'status': 'PASS', 'freeze_sha256': pin, 'groups': result,
            'largest_red_replot_difference_mm': layout_difference, 'unique_source_curves': 14}


def main():
    from independent import audit

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('capture', 'replay', 'audit'))
    cli.add_argument('--freeze-sha256', required=True)
    args = cli.parse_args()
    p, freeze = [load(HERE / name) for name in ('protocol.json', 'freeze.json')]
    pin = digest(HERE / 'freeze.json')
    require(pin == args.freeze_sha256 and freeze['version'] == p['version'] and freeze['before_first_extraction'],
            'externally pinned analysis')
    for name, sha in freeze['files_sha256'].items():
        require(digest(HERE/name) == sha, f'bound implementation {name}')
    source = OWNER/p['source']['file']
    require(source.stat().st_size == p['source']['original_bytes'] and digest(source) == p['source']['sha256'],
            'original article bytes')
    parent = OWNER / 'docs/results/2026/11-25/block-load-memory-verification.json'
    require(digest(parent) == p['parent_owner_receipt_sha256'] and load(parent)['status'] == 'PASS',
            'bound prior model evidence')
    out = HERE/'results'
    capture = args.action == 'capture'

    def retain(name, value):
        file, raw = out/f'{name}.json', serialize(value)
        if capture:
            with file.open('xb') as stream:
                stream.write(raw)
        else:
            require(file.read_bytes() == raw, f'identical {name}')

    if capture:
        out.mkdir()
        retain('first-attempt', {'exclusive': True, 'freeze_sha256': pin})
    if args.action == 'audit':
        retain('audit', audit(p, load(out/'traces.json'), load(out/'study.json')))
    else:
        extracted = parse_pdf(source, p)
        retain('traces', extracted)
        result = analyze(p, pin, extracted)
        retain('study', result)
        # Audit the independently decoded archived representation.
        retain('audit', audit(p, load(out/'traces.json'), load(out/'study.json')))
    print(json.dumps({'status': 'PASS', 'scientific_sha256': {
        key: digest(out/f'{key}.json') for key in ('traces', 'study', 'audit')}}))


if __name__ == '__main__':
    main()
