"""Evaluate matched query forecasts issued one to three checkpoints earlier."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from cadence import average, forecast, matched_age, minus, require, signs, summary

HERE = Path(__file__).resolve().parent
SPARSE = HERE.with_name('crack-front-sparse-forecast-v1')
FORECAST = HERE.with_name('crack-front-forecast-v1')
FILES = ('README.md', 'protocol.json', 'cadence.py', 'run.py', 'tests/test_cadence.py')
sys.path.insert(0, str(SPARSE))

from sparse import interpolate_readings, paired_bounds


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(',', ':')) + '\n').encode()


def bind(plan):
    frozen = SPARSE / 'freeze.json'
    observed = SPARSE / 'results/study.json'
    require(digest(frozen) == plan['sparse_freeze_sha256'] and digest(observed) == plan['sparse_result_sha256'],
            'same sparse forecast and result')
    pinned = load(frozen)['files_sha256']
    for f in ('protocol.json', 'sparse.py'):
        require(digest(SPARSE / f) == pinned[f], f'unchanged sparse component {f}')
    sparse_plan = load(SPARSE / 'protocol.json')
    fp = FORECAST / 'freeze.json'
    require(digest(fp) == sparse_plan['forecast_freeze_sha256'], 'pinned original forecast method')
    source = load(fp)['files_sha256']
    for f in ('run.py', 'predict.py', 'protocol.json'):
        require(digest(FORECAST / f) == source[f], f'unchanged original method {f}')
    require(plan['dataset_doi'] == sparse_plan['dataset_doi'], 'same optical source')
    return sparse_plan, load(observed)


def scores(grid, prediction, truth, scale, fronts, checks):
    residual = [x - y for x, y in zip(prediction, truth, strict=True)]
    result = fronts.errors(grid, residual, scale, fronts.absolute_area)
    checks.check_errors(grid, residual, result, scale)
    result['signed_leading_error_mm'] = max(prediction) - max(truth)
    return result, residual


def evaluate(donor0, donor1, target0, target1, sites, r, scale, fronts, checks):
    profiles = (donor0, donor1, target0, target1)
    grid = sorted(set(sites).union(*(p.curve.positions for p in profiles)))
    # The target query grid contributes quadrature knots only. Its values enter scoring below.
    old, latest = [checks.interpolate(p.curve, grid) for p in (donor0, donor1)]
    observations = tuple(target0.curve.at(y) for y in sites)
    require(list(observations) == checks.interpolate(target0.curve, sites), 'independent probe reading')
    offsets = tuple(target - donor for target, donor in
                    zip(observations, checks.interpolate(donor0.curve, sites), strict=True))
    correction = [interpolate_readings(sites, offsets, y) for y in grid]
    advance = donor1.width_mean - donor0.width_mean
    require(advance > 0 and all(a <= b for a, b in zip(old, latest, strict=True)),
            'ordered archived donor advance')
    first, second = forecast(old, latest, correction, advance)
    truth = checks.interpolate(target1.curve, grid)
    local, local_error = scores(grid, first, truth, scale, fronts, checks)
    uniform, uniform_error = scores(grid, second, truth, scale, fronts, checks)
    constraint, audit = paired_bounds(grid, local_error, uniform_error, r, scale, fronts.absolute_area)
    nominal = minus(local['width_MAE_mm'], uniform['width_MAE_mm'])
    require(constraint[0] <= nominal[1] and nominal[0] <= constraint[1], 'contains zero-readout-error comparison')
    return {
        'issue_cycle': target0.cycle, 'query_cycle': target1.cycle, 'elapsed_cycles': target1.cycle - target0.cycle,
        'donor_issue_cycle': donor0.cycle, 'donor_query_cycle': donor1.cycle, 'readings_mm': observations,
        'width_mean_advance_mm': advance, 'spatial': local, 'uniform': uniform,
        'bounded_spatial_minus_uniform_mm': constraint, 'nominal_spatial_minus_uniform_mm': nominal,
        'verified_area_segments_per_arm': len(grid) - 1, 'independent_robust_segments': audit,
    }


def reconcile(row, earlier):
    require(all(row[c] == earlier[c] for c in ('issue_cycle', 'query_cycle', 'donor_issue_cycle', 'donor_query_cycle')),
            'same one-step identities')
    same = earlier['layouts']['three_corrected']
    for arm in ('spatial', 'uniform'):
        require(encoded(row[arm]) == encoded(same[arm]), 'exact one-step integral and extrema reconciliation')
    require(encoded(row['bounded_spatial_minus_uniform_mm']) ==
            encoded(same['bounded_spatial_minus_uniform_width_MAE_mm']), 'exact one-step error enclosure')


def study(plan, sparse_plan, previous, freeze_pin):
    sys.path.insert(0, str(FORECAST))
    producer = runpy.run_path(str(FORECAST / 'run.py'))
    design = load(FORECAST / 'protocol.json')
    source = producer['inputs'](design)
    sys.path.insert(0, str(producer['SOURCE']))
    import fronts
    import checks

    all_data, coordinate_rows = producer['profiles'](design, source, fronts, checks)
    phase = design['lower_load_checkpoints']
    radii = Q(sparse_plan['axial_error_radius_mm'])
    limits = list(map(Q, design['transverse_span_mm']))
    sites = tuple(limits[0] + Q(f) * (limits[1] - limits[0]) for f in sparse_plan['probe_fractions'])
    scale = design['area_ticks_per_square_mm']
    declared = design['repeat_pair']
    horizons = plan['ordinal_horizons']
    all_dirs = {}
    matched_rows = []
    count = {'coordinate_rows': coordinate_rows, 'query_roles': 0, 'one_step_checks': 0,
             'verified_area_segments': 0, 'independent_robust_segments': 0}
    for u, v in (declared, declared[::-1]):
        direction = f'{u}_to_{v}'
        donor, target = all_data[u], all_data[v]
        require(len(donor) == len(target) == 8, 'frozen nominal repeat cohort')
        earlier = {r['query_cycle']: r for r in previous['directions'][direction]['cases']}
        cases = []
        for h in horizons:
            for j in range(h, len(target)):
                i = j - h
                card = evaluate(donor[i], donor[j], target[i], target[j], sites, radii, scale, fronts, checks)
                if h == 1:
                    reconcile(card, earlier[card['query_cycle']])
                    count['one_step_checks'] += 1
                case = {**card, 'query_ordinal': j, 'issue_ordinal': i, 'horizon': h, 'phase_change': i < phase <= j}
                cases.append(case)
                count['query_roles'] += 1
                count['verified_area_segments'] += 2 * card['verified_area_segments_per_arm']
                count['independent_robust_segments'] += card['independent_robust_segments']
        match = matched_age(cases, horizons, plan['age_comparison'], radii)
        matched_rows.extend(match['matched_differences'])
        all_dirs[direction] = {'cases': cases, 'matched': match,
                               'full_by_horizon': {str(h): summary([r for r in cases if r['horizon'] == h])
                                                   for h in horizons}}
    nominal = [r['age_difference_mm'] for r in matched_rows]
    bounds = [r['age_difference_with_reading_error_mm'] for r in matched_rows]
    count['matched_query_age_contrasts'] = len(matched_rows)
    require(count['one_step_checks'] == 14 and count['query_roles'] == 36 and
            count['matched_query_age_contrasts'] == 10, 'complete supported horizons and destinations')
    return {'status': 'PASS', 'version': plan['version'], 'freeze_sha256': freeze_pin, 'counts': count,
            'pooled_age_contrasts': {'nominal_far_minus_near_mm': average(nominal),
                                     'bounded_far_minus_near_mm': average(bounds),
                                     'nominal_signs': signs(nominal), 'bounded_signs': signs(bounds)},
            'directions': all_dirs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'capture', 'replay'))
    parser.add_argument('--freeze-sha256')
    args = parser.parse_args()
    plan = load(HERE / 'protocol.json')
    sparse_plan, previous = bind(plan)
    frozen, output = HERE / 'freeze.json', HERE / 'results'
    stamp = {'version': plan['version'], 'before_first_age_comparison': True,
             'files_sha256': {f: digest(HERE / f) for f in FILES}}
    if args.action == 'freeze':
        require(not output.exists(), 'freeze before analysis')
        with frozen.open('xb') as f:
            f.write(encoded(stamp))
        print(digest(frozen))
        return
    pin = args.freeze_sha256
    require(digest(frozen) == pin and load(frozen) == stamp, 'externally pinned age contrast')
    capture = args.action == 'capture'
    if capture:
        output.mkdir()

    def retain(name, value):
        path = output / f'{name}.json'
        body = encoded(value)
        if capture:
            with path.open('xb') as f:
                f.write(body)
        else:
            require(path.read_bytes() == body, f'byte-identical replay {name}')

    retain('first-attempt', {'freeze_sha256': pin, 'exclusive': True})
    result = study(plan, sparse_plan, previous, pin)
    retain('study', result)
    print(json.dumps({'status': result['status'], 'counts': result['counts'],
                      'study_sha256': digest(output / 'study.json')}))


if __name__ == '__main__':
    main()
