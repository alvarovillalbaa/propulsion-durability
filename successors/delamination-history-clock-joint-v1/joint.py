"""Exact joint target sensitivity for fixed high-cycle and block forecasts."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'delamination-history-clock-v1/results'


def candidates(boxes, exposure, blocks):
    values = [set(edge) for edge in boxes]
    for anchor, limits in enumerate(boxes):
        for direction in (-1,1):
            chain = set(limits)
            stop = len(boxes) if direction==1 else -1
            for k in range(anchor+direction, stop, direction):
                j = min(k,k-direction)
                chain = {x+direction*y for x in chain for y in (exposure[j],blocks[j])}
                values[k].update(q for q in chain if boxes[k][0]<=q<=boxes[k][1])
    return values


def independent_candidates(boxes, exposure, blocks):
    jumps = list(zip(exposure,blocks,strict=True))
    out = []
    for k,(lo,hi) in enumerate(boxes):
        record = set()
        for j,edges in enumerate(boxes):
            for offsets in product(*jumps[min(j,k):max(j,k)]):
                sign = 1 if k>=j else -1
                for value in (edge+sign*sum(offsets) for edge in edges):
                    if lo<=value<=hi:
                        record.add(value)
        out.append(record)
    return out


def difference(a, b, observed):
    return abs(a-observed)-abs(b-observed)


def extreme(nodes, exposure, blocks, choose):
    chain = {p:(Q(0),(p,)) for p in nodes[0]}
    for layer,a,b in zip(nodes[1:],exposure,blocks,strict=True):
        chain = {q:choose((score+difference(a,b,q-p),(*path,q)) for p,(score,path) in chain.items()) for q in layer}
    score,path = choose(chain.values())
    return score/len(exposure),path


def backward(nodes, exposure, blocks, choose):
    trailing={x:Q(0) for x in nodes[-1]}
    for i in reversed(range(len(exposure))):
        trailing={a:choose(abs(exposure[i]+a-b)-abs(blocks[i]+a-b)+c for b,c in trailing.items()) for a in nodes[i]}
    return choose(trailing.values())/len(exposure)


def bounds(boxes, exposure, blocks):
    nodes = candidates(boxes,exposure,blocks)
    separate = independent_candidates(boxes,exposure,blocks)
    assert nodes==separate
    result={}
    for label, choose in (('lower',min),('upper',max)):
        value,path=extreme(nodes,exposure,blocks,choose)
        assert value==backward(separate,exposure,blocks,choose)
        assert all(lo<=p<=hi for p,(lo,hi) in zip(path,boxes,strict=True))
        assert value==sum(difference(a,b,y-x) for a,b,x,y in
                          zip(exposure,blocks,path,path[1:]))/len(exposure)
        result[label]={'MAE_difference_mm':value,'attaining_ordinates_mm':path}
    return {'candidate_counts':[len(n) for n in nodes],**result}


def read(path, sha):
    data=path.read_bytes()
    assert sha256(data).hexdigest()==sha
    return json.loads(data)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--capture', action='store_true')
    args=cli.parse_args()
    p=json.loads((HERE/'protocol.json').read_bytes())
    readings=read(PARENT/'readings.json',p['parent_readings_sha256'])
    study=read(PARENT/'study.json',p['parent_study_sha256'])
    assert study['status']=='PASS'
    outcomes=[]
    for fold in study['folds']:
        for specimen,term in fold['predictions'].items():
            series=readings['series'][specimen]
            boxes=[tuple(map(Q,series[k]['mm'])) for k in sorted(series,key=int)]
            x,y=[list(map(Q, term['forecasts_mm'][arm])) for arm in ('exposure','blocks')]
            out=bounds(boxes,x,y)
            lower,upper=[out[name]['MAE_difference_mm'] for name in ('lower','upper')]
            low_independent,high_independent=map(Q,term['reading_sensitivity_mm'])
            assert low_independent<=lower<=Q(term['exposure_minus_blocks_MAE_mm'])<=upper<=high_independent
            outcomes.append({'donors':fold['donors'],'target':specimen,**out})
    result={'status':'PASS','version':p['version'],'parent_study_sha256':p['parent_study_sha256'],
            'cases':outcomes,'certified_extrema':2*len(outcomes)}
    raw=(json.dumps(result,default=str,sort_keys=True,separators=(',',':'))+'\n').encode()
    path=HERE/'joint-results.json'
    if args.capture:
        with path.open('xb') as stream:
            stream.write(raw)
    else:
        assert path.read_bytes()==raw
    print(json.dumps({'status':'PASS','sha256':sha256(raw).hexdigest(),'certified_extrema':result['certified_extrema']}))


if __name__=='__main__':
    main()
