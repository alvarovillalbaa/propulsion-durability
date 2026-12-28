"""Build the shared-rate face, preserving basis attempts and exact alignments."""

from fractions import Fraction as Q
import importlib
import sys

from source import HERE, PARENT, parent, sha

OBJECTIVE = {'E':Q(-1)}


def restrict(row, training, error, by_block):
    block = row.get('block_id')
    if block is None or by_block[block]!=training or 'E' not in row['coefficients']:
        return row
    coefficients = dict(row['coefficients'])
    weight = coefficients.pop('E')
    return {**row,'coefficients':coefficients,'bound':row['bound']-weight*error}


def trim(rows, margin):
    indexed = {r['row_id']:r for r in rows}
    for row in rows:
        if not row['kind'].startswith('BRIDGE_'):
            yield row
            continue
        key = row['row_id']
        other = indexed[key[:-1]+('L' if key[-1]=='U' else 'U')]
        a,b = row['coefficients'],other['coefficients']
        terms = {n:(1-margin)*a.get(n,0)-margin*b.get(n,0) for n in a.keys()|b.keys()}
        yield {**row,'coefficients':{n:v for n,v in terms.items() if v},
               'bound':(1-margin)*row['bound']-margin*other['bound']}


def shape_rows(layout,shape):
    signs = {'ordered':(), 'convex':(1,), 'concave':(-1,), 'affine':(1,-1)}[shape]
    for a,b,c in zip(layout['groups'],layout['groups'][1:],layout['groups'][2:]):
        x,y,z = [Q(g['gamma']) for g in (a,b,c)]
        for s in signs:
            yield {'row_id':f'C:{b["gamma"]}:{s}','kind':'RATE_CURVATURE','middle_gamma':b['gamma'],'sign':s,
                   'coefficients':{a['variable']:-s*(z-y)/(z-x), b['variable']:Q(s),
                                   c['variable']:-s*(y-x)/(z-x)},'bound':Q(0)}


def discover(model, simplex, variables, rows, name, protocol, capture):
    old = parent()
    linear = old.module('_transfer_linear',old.PRIOR_KERNEL/'linear.py')
    path = HERE/'results/bases'/f'{name}.json'
    if len(variables)>protocol['max_variables'] or len(rows)>protocol['max_constraints']:
        raise ValueError('registered LP dimensions exceeded')
    if capture:
        attempts = []
        for settings in protocol['basis_attempts']:
            entry = {'settings':settings}
            try:
                basis = linear.propose(simplex,rows,variables,OBJECTIVE,*settings,protocol['max_pivots'])
                entry['basis'] = basis
                x,dual = linear.reconstruct(model,variables,rows,OBJECTIVE,basis)
            except (AssertionError, ArithmeticError, ValueError, KeyError) as exc:
                attempts.append({**entry,'status':'REFUSED','reason':str(exc)})
            else:
                attempts.append({**entry,'status':'PASS'})
                break
        old.write(path,{'attempts':attempts})
    else:
        attempts = old.load(path)['attempts']
        if (not attempts or [r['settings'] for r in attempts]!=protocol['basis_attempts'][:len(attempts)] or
                any(r['status']!='REFUSED' for r in attempts[:-1])):
            raise ValueError('exact basis replay manifest')
        if attempts[-1]['status']=='PASS':
            x,dual = linear.reconstruct(model,variables,rows,OBJECTIVE,attempts[-1]['basis'])
    if attempts[-1]['status']!='PASS':
        raise ArithmeticError(f'no accepted rational basis for {name}')
    return x,dual,{'basis_sha256':sha(path),'attempts':len(attempts),'refusals':len(attempts)-1}


def frozen_alignment(blocks, rates, margin):
    # Use the already-audited fixed-rate optimum and independently recover a start at each block.
    sys.path.insert(0,str(PARENT))
    try:
        bench = importlib.import_module('benchmark')
    finally:
        sys.path.remove(str(PARENT))
    error,support = bench.midpoint_optimum(blocks,rates,margin)
    intervals,lows,highs = bench.original_rows(blocks,rates,margin)
    increments = [(b-a,d-c) for a,b,c,d in zip(lows,lows[1:],highs,highs[1:])]
    reachable = []
    for i,((hi,_),(lo,_)) in enumerate(intervals):
        a,b = hi-error,lo+error
        if i:
            c,d = reachable[-1]
            a = max(a,c+increments[i-1][0])
            b = min(b,d+increments[i-1][1])
        if a>b:
            raise ValueError('fixed-rate optimum failed to attain its corridor')
        reachable.append((a,b))
    path = [sum(reachable[-1])/2]
    for (low,high),(a,b) in zip(reversed(reachable[:-1]),reversed(increments),strict=True):
        left = max(low,path[-1]-b)
        right = min(high,path[-1]-a)
        if left>right:
            raise ValueError('fixed-rate backward recovery')
        path.append((left+right)/2)
    return {'minimum_mm':error,'binding_pair':support,'block_starts_mm':list(reversed(path))}
