"""Capture or replay sparse-readout next-checkpoint forecasts."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from sparse import paired_bounds, restore

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name('crack-front-forecast-v1')
FILES = ('protocol.json', 'README.md', 'sparse.py', 'run.py', 'tests/test_sparse.py')


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, default=str) + '\n').encode()


def bind(plan):
    frozen = PARENT / 'freeze.json'
    result = PARENT / 'results/study.json'
    require(digest(frozen) == plan['forecast_freeze_sha256'] and
            digest(result) == plan['forecast_result_sha256'], 'pinned full-profile forecast')
    manifest = load(frozen)
    for name in ('run.py', 'predict.py', 'protocol.json'):
        require(digest(PARENT / name) == manifest['files_sha256'][name], f'unchanged parent {name}')
    return load(result)


def score(grid, estimate, observed, scale, fronts, audit):
    residual = [a - b for a, b in zip(estimate, observed, strict=True)]
    report = fronts.errors(grid, residual, scale, fronts.absolute_area)
    audit.check_errors(grid, residual, report, scale)
    report['signed_leading_error_mm'] = max(estimate) - max(observed)
    return report, residual


def bound_subtract(a, b):
    return [a[0] - b[1], a[1] - b[0]]


def analyze_case(plan, parent_plan, last, following, origin, truth, prior_case, fronts, audit):
    bl, br = map(Q, parent_plan['transverse_span_mm'])
    sites = tuple(bl + (br - bl) * Q(f) for f in plan['probe_fractions'])
    require(bl < sites[0] < sites[1] < sites[2] < br, 'ordered fixed readout positions')
    require((last.cycle, following.cycle, origin.cycle, truth.cycle) ==
            tuple(prior_case[k] for k in ('donor_start_cycle', 'donor_end_cycle',
                                         'target_issue_cycle', 'target_query_cycle')),
            'unchanged observation cutoff and designation')
    grid = sorted(set(sites).union(*(r.curve.positions for r in (last, following, origin, truth))))
    # Only these three scalar values of the current target enter the sparse reconstruction.
    readings = tuple(origin.curve.at(x) for x in sites)
    require(list(readings) == audit.interpolate(origin.curve, sites), 'independent probe interpolation')
    donor = audit.interpolate(last.curve, grid)
    donor_readings = audit.interpolate(last.curve, sites)
    bases = restore(grid, donor, sites, donor_readings, readings)
    actual_now = audit.interpolate(origin.curve, grid)
    actual_next = audit.interpolate(truth.curve, grid)
    bases['full_previous'] = actual_now
    site_indices = [grid.index(x) for x in sites]
    require(bases['center_shift'][site_indices[1]] == readings[1] and
            all(tuple(bases[key][i] for i in site_indices) == readings
                for key in ('three_linear', 'three_corrected')), 'exact sparse reading constraints')
    advance = [b - a for a, b in zip(donor, audit.interpolate(following.curve, grid), strict=True)]
    mean = following.width_mean - last.width_mean
    require(mean > 0 and all(gain >= 0 for gain in advance), 'nonnegative archived advances')
    radius = Q(plan['axial_error_radius_mm'])
    scale = parent_plan['area_ticks_per_square_mm']
    results = {}
    audited = 0
    for name in plan['layouts']:
        base = bases[name]
        restored, _ = score(grid, base, actual_now, scale, fronts, audit)
        local, a = score(grid, [x + dx for x, dx in zip(base, advance, strict=True)],
                         actual_next, scale, fronts, audit)
        uniform, b = score(grid, [x + mean for x in base], actual_next, scale, fronts, audit)
        nominal = bound_subtract(local['width_MAE_mm'], uniform['width_MAE_mm'])
        item = {'reconstruction': restored, 'spatial': local, 'uniform': uniform,
                'nominal_spatial_minus_uniform_width_MAE_mm': nominal}
        if name == 'full_previous':
            for key, new in (('donor_spatial', local), ('donor_uniform', uniform)):
                old = prior_case['scores'][key]
                lo, hi = map(Q, old['width_MAE_mm'])
                now = new['width_MAE_mm']
                require(now[0] <= hi and lo <= now[1]
                        and new['maximum_error_mm'] == Q(old['maximum_error_mm'])
                        and new['signed_leading_error_mm'] == Q(old['signed_leading_error_mm']),
                        'reconciled full-profile controls')
        else:
            enclosure, checks = paired_bounds(grid, a, b, radius, scale, fronts.absolute_area)
            require(enclosure[0] <= nominal[1] and nominal[0] <= enclosure[1],
                    'perturbation bound includes the nominal case')
            item['bounded_spatial_minus_uniform_width_MAE_mm'] = enclosure
            audited += checks
        results[name] = item
    return {
        'phase': prior_case['phase'], 'issue_cycle': origin.cycle, 'query_cycle': truth.cycle,
        'donor_issue_cycle': last.cycle, 'donor_query_cycle': following.cycle,
        'sites_mm': sites, 'observed_extensions_mm': readings, 'forecast_mean_advance_mm': mean,
        'layouts': results, 'joint_segments': len(grid) - 1, 'independent_robust_integrals': audited,
    }


def pooled(pairs):
    n = len(pairs)
    return [sum(pair[i] for pair in pairs) / n for i in range(2)]


def tally(rows, layouts):
    summary = {}
    for name in layouts:
        cases = [r['layouts'][name] for r in rows]
        result = {'cases': len(cases)}
        for arm in ('reconstruction', 'spatial', 'uniform'):
            metrics = [c[arm] for c in cases]
            result[arm] = {
                'width_MAE_mm': pooled([r['width_MAE_mm'] for r in metrics]),
                'mean_absolute_leading_error_mm': sum(abs(r['signed_leading_error_mm']) for r in metrics) / len(rows),
                'maximum_absolute_profile_error_mm': max(r['maximum_error_mm'] for r in metrics),
            }
        for name_of_bound in ('nominal', 'bounded'):
            field = name_of_bound + '_spatial_minus_uniform_width_MAE_mm'
            if field in cases[0]:
                bounds = [c[field] for c in cases]
                better = sum(hi < 0 for _, hi in bounds)
                worse = sum(lo > 0 for lo, _ in bounds)
                result[name_of_bound] = {'pooled_difference_mm': pooled(bounds),
                                         'spatial_better': better, 'uniform_better': worse,
                                         'unresolved_or_tied': len(cases) - better - worse}
        summary[name] = result
    return summary


def study(plan, pin, parent_result):
    sys.path.insert(0, str(PARENT))
    parent = runpy.run_path(str(PARENT / 'run.py'))
    parent_plan = load(PARENT / 'protocol.json')
    source_plan = parent['inputs'](parent_plan)
    require(plan['dataset_doi'] == source_plan['dataset_doi']
            and plan['probe_fractions'] == source_plan['probe_fractions'], 'unchanged optical archive and sites')
    sys.path.insert(0, str(parent['SOURCE']))
    import fronts
    import checks

    data, coordinate_rows = parent['profiles'](parent_plan, source_plan, fronts, checks)
    directions = {}
    layouts = plan['layouts']
    pair = parent_plan['repeat_pair']
    counts = {'coordinate_rows': coordinate_rows, 'cases': 0, 'scores': 0,
              'sparse_contrast_bounds': 0, 'independently_checked_robust_segments': 0}
    for don, tar in (pair, pair[::-1]):
        key = f'{don}_to_{tar}'
        previous = parent_result['directions'][key]['cases']
        paired = zip(data[don][:-1], data[don][1:], data[tar][:-1], data[tar][1:], previous, strict=True)
        rows = [analyze_case(plan, parent_plan, a, b, c, d, old, fronts, checks)
                for a, b, c, d, old in paired]
        counts['cases'] += len(rows)
        counts['scores'] += len(rows) * len(layouts) * 3
        counts['sparse_contrast_bounds'] += len(rows) * (len(layouts) - 1)
        counts['independently_checked_robust_segments'] += sum(r['independent_robust_integrals'] for r in rows)
        directions[key] = {'pooled': tally(rows, layouts), 'cases': rows,
                           'by_phase': {phase: tally([r for r in rows if r['phase'] == phase], layouts)
                                        for phase in ('lower_load', 'transition', 'higher_load')}}
    return {'status': 'PASS', 'version': plan['version'], 'freeze_sha256': pin, 'counts': counts,
            'axial_error_radius_mm': Q(plan['axial_error_radius_mm']), 'directions': directions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'capture', 'replay'))
    parser.add_argument('--freeze-sha256')
    args = parser.parse_args()
    plan = load(HERE / 'protocol.json')
    parent = bind(plan)
    freeze = HERE / 'freeze.json'
    out = HERE / 'results'
    design = {'version': plan['version'], 'before_scoring': True,
              'files_sha256': {name: digest(HERE / name) for name in FILES}}
    if args.action == 'freeze':
        require(not out.exists(), 'freeze before scoring')
        with freeze.open('xb') as stream:
            stream.write(encoded(design))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == design, 'pinned sparse forecast design')
    capture = args.action == 'capture'
    if capture:
        out.mkdir()

    def retain(name, payload):
        target = out / f'{name}.json'
        body = encoded(payload)
        if capture:
            with target.open('xb') as stream:
                stream.write(body)
        else:
            require(target.read_bytes() == body, f'exact replay {name}')

    retain('first-attempt', {'freeze_sha256': pin, 'exclusive': True})
    result = study(plan, pin, parent)
    retain('study', result)
    print(json.dumps({'status': 'PASS', 'counts': result['counts'], 'study_sha256': digest(out / 'study.json')}))


if __name__ == '__main__':
    main()
