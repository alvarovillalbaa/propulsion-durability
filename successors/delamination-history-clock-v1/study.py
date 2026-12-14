"""Compare the same trained delamination transient on two transfer clocks."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from figure import ensure, render

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = OWNER/'docs/results/2026/11-25/repeated-upstep-verification.json'


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), default=str, allow_nan=False)+'\n').encode()


def bind_solver(protocol):
    previous = load(PRIOR)
    ensure(previous['status']=='PASS' and digest(PRIOR)==protocol['parent_owner_receipt_sha256'],
           'pinned earlier model-structure evidence')
    references = protocol['fit_solver']
    path = OWNER/references['path']
    receipt = OWNER/references['receipt']
    origin = load(receipt)
    ensure(digest(receipt)==references['receipt_sha256'] and origin['status']=='PASS' and
           digest(path)==origin['files_sha256'][references['path']],
           'pinned earlier exact nonnegative solver')
    spec = importlib.util.spec_from_file_location('frozen_load_memory_fit', path)
    fit = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = fit
    spec.loader.exec_module(fit)
    return fit


def primitive(n, H):
    u = min(n, H)
    return Q(u*(2*H-u), 2*H) if H else Q(0)


def increment(p, q, horizon, rate, interaction):
    return rate*(q-p)+interaction*(primitive(q, horizon)-primitive(p, horizon))


def fit_card(rows, H, solver):
    cards = [(q-p, primitive(q, H)-primitive(p, H), y) for p, q, y in rows]
    tt = sum(t*t for t, _, _ in cards)
    tx = sum(t*x for t, x, _ in cards)
    xx = sum(x*x for _, x, _ in cards)
    ty = sum(t*y for t, _, y in cards)
    xy = sum(x*y for _, x, y in cards)
    gain, steady = solver.coefficients({'H': solver.Moments(tt, tx, xx, ty, xy)})
    rate = steady['H']
    sse = sum((t*rate+x*gain-y)**2 for t,x,y in cards)
    return {'horizon_cycles':H, 'rate_mm_per_cycle':rate, 'transient_mm_per_cycle':gain, 'donor_SSE_mm2':sse}


def increments(readings, grid):
    edges = [readings[str(n)]['mm'] for n in grid]
    return [[a, b, (lo+hi-l0-h0)/2, lo-h0, hi-l0]
            for a, b, (l0,h0), (lo,hi) in zip(grid,grid[1:],edges,edges[1:])]


def metrics(expected, observed):
    signed = [x-y for x,y in zip(expected, observed, strict=True)]
    return {'increment_MAE_mm':sum(map(abs,signed))/len(signed),
            'worst_increment_mm':max(map(abs,signed)), 'endpoint_signed_mm':sum(signed)}


def target_report(grid_rows, card, constant, target_duration, donor_duration):
    horizon = card['horizon_cycles']
    H_scaled = Q(horizon*target_duration, donor_duration)
    forecast = {'constant': [], 'exposure': [], 'blocks': []}
    deltas = []
    for p,q,y,lo,hi in grid_rows:
        base = increment(p,q,0,constant['rate_mm_per_cycle'],Q(0))
        per_cycle, per_block = (increment(p,q,H,card['rate_mm_per_cycle'],card['transient_mm_per_cycle'])
                                for H in (horizon,H_scaled))
        for key,value in zip(forecast, (base, per_cycle, per_block), strict=True):
            forecast[key].append(value)
        diffs = [abs(per_cycle-v)-abs(per_block-v) for v in (lo, hi)]
        deltas.append([min(diffs), max(diffs)])
    observed = [row[2] for row in grid_rows]
    summary = {k:metrics(values, observed) for k,values in forecast.items()}
    overall = [sum(d[i] for d in deltas)/len(deltas) for i in (0,1)]
    return {'forecasts_mm':forecast, 'summary':summary,
            'exposure_minus_blocks_MAE_mm':summary['exposure']['increment_MAE_mm']-summary['blocks']['increment_MAE_mm'],
            'reading_sensitivity_mm':overall}


def analyze(protocol, observations, solver, pin):
    grid = protocol['grid_high_cycles']
    by_specimen = {name:increments(rows, grid) for name,rows in observations['series'].items()}
    duration = {k:g['nominal_high_block_cycles'] for k,g in protocol['figure']['series'].items()}
    folds = []
    for f in protocol['folds']:
        donors, targets = f['donors'], f['targets']
        ensure(not set(donors)&set(targets) and len({duration[k] for k in donors})==1, 'disjoint same-duration donors')
        D = duration[donors[0]]
        rows = [row[:3] for name in donors for row in by_specimen[name]]
        fits = [fit_card(rows, n*D, solver) for n in protocol['candidate_decay_donor_blocks']]
        chosen = min(fits, key=lambda x:(x['donor_SSE_mm2'],x['horizon_cycles']))
        constant = fit_card(rows, 0, solver)
        predictions = {key:target_report(by_specimen[key], chosen, constant, duration[key], D) for key in targets}
        folds.append({**f, 'fit_candidates':fits, 'selected':chosen, 'constant':constant, 'predictions':predictions})
    return {'status':'PASS','freeze_sha256':pin,'grid_rows':by_specimen,'folds':folds}


def main():
    from independent import audit

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('capture','replay','audit'))
    cli.add_argument('--freeze-sha256', required=True)
    args = cli.parse_args()
    protocol, freeze = (load(HERE/f'{x}.json') for x in ('protocol','freeze'))
    pin = digest(HERE/'freeze.json')
    ensure(pin==args.freeze_sha256 and freeze['before_first_extraction'] and freeze['version']==protocol['version'],
           'externally pinned study')
    for path,h in freeze['files_sha256'].items():
        ensure(digest(HERE/path)==h, f'frozen source {path}')
    source = OWNER/protocol['source']['file']
    ensure(digest(source)==protocol['source']['sha256'], 'pinned article')
    out = HERE/'results'
    capture = args.action=='capture'

    def retain(key, obj):
        p = out/f'{key}.json'
        if capture:
            with p.open('xb') as f:
                f.write(encoded(obj))
        else:
            ensure(p.read_bytes()==encoded(obj), f'byte-identical {key}')

    if capture:
        out.mkdir()
        retain('first-attempt', {'exclusive':True,'freeze_sha256':pin})
    if args.action!='audit':
        solver = bind_solver(protocol)
        readings = render(source, protocol['figure'], protocol['grid_high_cycles'])
        retain('readings', readings)
        retain('study', analyze(protocol, readings, solver, pin))
    ensure(load(out/'study.json')['freeze_sha256']==pin,'same frozen analysis')
    retain('audit', audit(protocol, load(out/'readings.json'), load(out/'study.json')))
    print(json.dumps({'status':'PASS','scientific_sha256':{
        k:digest(out/f'{k}.json') for k in ('readings','study','audit')}}))


if __name__=='__main__':
    main()
