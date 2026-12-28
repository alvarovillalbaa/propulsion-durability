"""Reopen the published figure readings and refit every donor corner."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from screen import Fit, Transfer, choose_fit, corner_ordinates, differences, feature, gram, scan

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'delamination-history-clock-v1'
JOINT = HERE.parent/'delamination-history-clock-joint-v1'
RECEIPT = OWNER/'docs/results/2026/11-25/delamination-history-clock-verification.json'


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),default=str,allow_nan=False)+'\n').encode()


def import_file(name, path):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    sys.path.insert(0,str(path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def bind(protocol):
    report = load(RECEIPT)
    assert report['status']=='PASS' and digest(RECEIPT)==protocol['parent_owner_receipt_sha256']
    for item,hash_ in report['files_sha256'].items():
        assert digest(OWNER/item)==hash_, item
    original = load(PARENT/'protocol.json')
    assert original['version']==protocol['parent_study']
    study = import_file('clock_original_study',PARENT/'study.py')
    engine = study.bind_solver(original)
    joint = import_file('clock_target_joint',JOINT/'joint.py').bounds
    return original,study,engine,joint


def direct_rows(grid, curves):
    return [(a,b,y) for curve in curves for a,b,y in zip(grid,grid[1:],differences(curve))]


def reference_fit(rows, horizons, parent, solver):
    reference = min((parent.fit_card(rows,H,solver) for H in horizons),
                    key=lambda x:(x['donor_SSE_mm2'],x['horizon_cycles']))
    H = reference['horizon_cycles']
    return Fit(H,reference['rate_mm_per_cycle'],reference['transient_mm_per_cycle'],
               sum(y*y for _,_,y in rows)-reference['donor_SSE_mm2'])


def normal_fit(grid, curves, horizons):
    """Centre regression uses direct increments as a control for the corner sums."""
    n = len(curves)
    step = grid[1]-grid[0]
    data = [y for curve in curves for y in differences(curve)]
    features = [feature(grid,H) for H in horizons]
    moments = [gram(step,b,n) for b in features]
    return choose_fit(horizons,moments,[step*sum(data),*(sum(x*y for x,y in zip(b*n,data,strict=True)) for b in features)])


def check_selected(grid, boxes, horizons, targets, results, parent, solver):
    reopened = set()
    for name, transfer in targets.items():
        case = results['targets'][name]
        for side in ('lower','upper'):
            saved = case['joint_target'][side]
            code = saved['corner']
            donor = corner_ordinates(boxes,code)
            expected = reference_fit(direct_rows(grid,donor),horizons,parent,solver)
            assert dict(expected._asdict())==saved['fit']
            path = saved['attaining_ordinates_mm']
            assert all(a<=p<=b for p,(a,b) in zip(path,transfer.boxes,strict=True))
            source = differences(path)
            x,y = transfer.predictions(expected)
            delta = sum(abs(a-c)-abs(b-c) for a,b,c in zip(x,y,source,strict=True))/len(x)
            assert delta==saved['MAE_difference_mm']
            reopened.add(code)
    return len(reopened)


def execute(plan, pin):
    original,parent,solver,joint = bind(plan)
    source = load(PARENT/'results/readings.json')
    old = load(PARENT/'results/study.json')
    old_joint = load(JOINT/'joint-results.json')
    assert source['series'].keys()==original['figure']['series'].keys()
    grid = original['grid_high_cycles']
    positions = {name:[tuple(map(Q,spec[str(t)]['mm'])) for t in grid]
                 for name,spec in source['series'].items()}
    durations = {name:card['nominal_high_block_cycles'] for name,card in original['figure']['series'].items()}
    expected = {(tuple(case['donors']),case['target']):case for case in old_joint['cases']}
    folds, revisited = [], 0
    for f in old['folds'][:2]:
        donors = f['donors']
        D = durations[donors[0]]
        boxes = [positions[name] for name in donors]
        targets = {name:Transfer(grid,positions[name],D,durations[name]) for name in f['targets']}
        horizons = [D*h for h in original['candidate_decay_donor_blocks']]
        assert all(durations[name]==D for name in donors) and all(D!=durations[name] for name in targets)
        middle = [[(a+b)/2 for a,b in positions[name]] for name in donors]
        fit = normal_fit(grid,middle,horizons)
        assert fit==reference_fit(direct_rows(grid,middle),horizons,parent,solver)
        assert f['selected']['horizon_cycles']==fit.horizon
        for name,transfer in targets.items():
            previous = f['predictions'][name]['forecasts_mm']
            a,b = transfer.predictions(fit)
            assert a==list(map(Q,previous['exposure'])) and b==list(map(Q,previous['blocks']))
            control = joint(transfer.boxes,a,b)
            for side in ('lower','upper'):
                assert control[side]['MAE_difference_mm']==Q(expected[tuple(donors),name][side]['MAE_difference_mm'])
        result = scan(grid,boxes,horizons,targets,joint)
        revisited += check_selected(grid,boxes,horizons,targets,result,parent,solver)
        folds.append({'donors':donors,'donor_duration':D,**result})
    audit = {'checked_fits':sum(r['corners'] for r in folds)*len(original['candidate_decay_donor_blocks']),
             'centre_donor_fits_reproduced':len(folds),'centre_target_ranges_reproduced':sum(len(r['targets']) for r in folds),
             'extremal_donor_corners_reopened_in_parent_solver':revisited}
    return {'status':'PASS','freeze_sha256':pin,'result_scope':'finite donor corners, continuous target ordinate boxes',
            'folds':folds,'audit':audit}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    args = cli.parse_args()
    pin = digest(HERE/'freeze.json')
    plan,freeze = (load(HERE/f'{name}.json') for name in ('protocol','freeze'))
    assert pin==args.freeze_sha256 and freeze['version']==plan['version'] and freeze['before_first_scan']
    for file,hash_ in freeze['files_sha256'].items():
        assert digest(HERE/file)==hash_, file
    out = HERE/'results'
    if args.action=='capture':
        out.mkdir()
        with (out/'first-attempt.json').open('xb') as file:
            file.write(encoded({'freeze_sha256':pin,'exclusive':True}))
    blob = encoded(execute(plan,pin))
    path = out/'study.json'
    if args.action=='capture':
        with path.open('xb') as file:
            file.write(blob)
    else:
        assert blob==path.read_bytes()
    print(json.dumps({'status':'PASS','sha256':sha256(blob).hexdigest(),'freeze_sha256':pin}))


if __name__=='__main__':
    main()
