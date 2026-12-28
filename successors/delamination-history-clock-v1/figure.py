"""Enclose Fig. 14a vector paint at fixed high-cycle queries."""

from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

NUMBER = re.compile(r'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?')


def ensure(predicate, message):
    if not predicate:
        raise ValueError(message)


def hull(points):
    def boundary(ordered):
        edge = []
        for x, y in ordered:
            while len(edge) >= 2:
                (a, b), (c, d) = edge[-2:]
                if (c-a)*(y-b) > (d-b)*(x-a):
                    break
                edge.pop()
            edge.append((x, y))
        return edge

    points = sorted(set(points))
    return boundary(points)[:-1] + boundary(reversed(points))[:-1]


def clipped_y(points, low, high):
    poly = hull(points)
    values = [y for x, y in poly if low <= x <= high]
    for (a, b), (c, d) in zip(poly, poly[1:]+poly[:1]):
        for x in (low, high):
            if min(a, c) < x < max(a, c):
                values.append(b+(d-b)*(x-a)/(c-a))
    return values


def extract(svg, metadata, grid):
    edges = [[Q(x) for x in metadata[key]] for key in
             ('x_left_edges_pt', 'x_right_edges_pt', 'y_bottom_edges_pt', 'y_top_edges_pt')]
    x0, x1, y0, y1 = [sum(line)/2 for line in edges]
    required = {tuple(z) for z in ((edges[0][0], edges[0][1], edges[3][0], edges[2][1]),
                                   (edges[1][0], edges[1][1], edges[3][0], edges[2][1]),
                                   (edges[0][0], edges[1][1], *edges[2]),
                                   (edges[0][0], edges[1][1], *edges[3]))}
    colors = {spec['fill']: name for name, spec in metadata['series'].items()}
    half = Q(metadata['x_reading_half_width_pt'])
    queries = {n: x0+(x1-x0)*n/metadata['x_range_cycles'] for n in grid[1:]}
    by_name = {name: {n: [] for n in queries} for name in colors.values()}
    for node in ElementTree.fromstring(svg).iter('{http://www.w3.org/2000/svg}path'):
        fill = node.get('fill')
        if fill not in colors and fill != 'rgb(14.901733%, 14.901733%, 14.901733%)':
            continue
        path = node.get('d', '')
        nums = NUMBER.findall(path)
        if not nums:
            continue
        xx, yy = [list(map(float, nums[i::2])) for i in (0, 1)]
        a, b, c, d = min(xx), max(xx), min(yy), max(yy)
        if a > float(x1)+1 or b < float(x0)-1 or c > float(y0)+1 or d < float(y1)-1:
            continue
        ensure(not node.get('transform'), 'plot paths in page coordinates')
        if fill not in colors:
            required.discard(tuple(map(Q, map(str, (a, b, c, d)))))
            continue
        candidate = [n for n, x in queries.items() if a < float(x+half)+0.01 and b > float(x-half)-0.01]
        if not candidate:
            continue
        ensure(len(nums) % 2 == 0 and re.fullmatch(r'[MLCZ\s]*', NUMBER.sub('', path)) is not None,
               'only Cartesian path points and cubic control points are supported')
        points = list(zip(map(Q, nums[::2]), map(Q, nums[1::2]), strict=True))
        for n in candidate:
            x = queries[n]
            if clipped_y(points, x-half, x+half):
                by_name[colors[fill]][n].append(points)
    ensure(not required, 'verified four frame edges of the labelled panel')
    padding = Q(metadata['y_reading_padding_mm'])
    readings = {}
    for name, strips in by_name.items():
        readings[name] = {'0': {'mm': [Q(0), Q(0)], 'paint': []}}
        for n, paths in strips.items():
            x = queries[n]
            candidates = [v for points in paths for v in clipped_y(points, x-half, x+half)]
            ensure(candidates, f'paint covers {name} at {n}')
            lo = (y0-max(candidates))*metadata['y_range_mm']/(y0-y1)-padding
            hi = (y0-min(candidates))*metadata['y_range_mm']/(y0-y1)+padding
            ensure(hi-lo <= Q(metadata['maximum_ordinate_interval_width_mm']), 'bounded plot reading')
            readings[name][str(n)] = {'mm': [lo, hi], 'strip_pt': [x-half, x+half], 'paint': paths}
    return readings


def render(source, metadata, grid):
    page = str(metadata['pdf_page'])
    with TemporaryDirectory(prefix='ae05-high-cycle-svg-') as tmp:
        svg = Path(tmp) / 'page.svg'
        subprocess.run(['pdftocairo', '-f', page, '-l', page, '-svg', str(source), str(svg)],
                       check=True, capture_output=True, timeout=45)
        ensure(0 < svg.stat().st_size < 24*1024**2, 'bounded figure page')
        raw = svg.read_bytes()
    return {'page_svg_sha256': sha256(raw).hexdigest(), 'series': extract(raw, metadata, grid)}
