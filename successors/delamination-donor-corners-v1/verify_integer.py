"""Recompute the registered result with exact integers in the target recurrence."""

from fractions import Fraction as Q
from math import lcm
from unittest.mock import patch
import argparse
import json

import run


def fast_bounds(boxes, exposure, blocks, parent):
    scale = lcm(*(v.denominator for q in (*boxes,exposure,blocks) for v in q))

    def lift(values):
        return [v.numerator*(scale//v.denominator) for v in values]

    fixed = [lift(q) for q in boxes]
    a,b = lift(exposure),lift(blocks)
    candidates = parent.candidates(fixed,a,b)
    other = parent.independent_candidates(fixed,a,b)
    assert candidates==other
    answers = {}
    for side, choose in (('lower',min),('upper',max)):
        states = {k:(0,(k,)) for k in candidates[0]}
        for n,(x,y) in enumerate(zip(a,b,strict=True),1):
            states = {k:choose((v+abs(x-k+j)-abs(y-k+j), (*path,k))
                               for j,(v,path) in states.items()) for k in candidates[n]}
        total,path = choose(states.values())
        backward = {k:0 for k in other[-1]}
        for i in reversed(range(len(a))):
            backward = {j:choose(v+abs(a[i]-k+j)-abs(b[i]-k+j) for k,v in backward.items())
                        for j in other[i]}
        assert total==choose(backward.values())
        assert total==sum(abs(x-(k-j))-abs(y-(k-j)) for x,y,j,k in zip(a,b,path,path[1:]))
        answers[side]={'MAE_difference_mm':Q(total,len(a)*scale),
                       'attaining_ordinates_mm':tuple(Q(v,scale) for v in path)}
    return answers


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--provisional',action='store_true',help='Emit the integer result before the reference completes')
    options=cli.parse_args()
    h=run.digest(run.HERE/'freeze.json')
    manifest=run.load(run.HERE/'freeze.json')
    for file,checksum in manifest['files_sha256'].items():
        assert run.digest(run.HERE/file)==checksum
    p=run.load(run.HERE/'protocol.json')
    proto,parent,solver,_=run.bind(p)
    maths=run.import_file('target_integer_source',run.JOINT/'joint.py')
    with patch.object(run,'bind',return_value=(proto,parent,solver,lambda boxes,a,b:fast_bounds(boxes,a,b,maths))):
        result=run.execute(p,h)
    raw=run.encoded(result)
    expected=run.HERE/'results/study.json'
    if not options.provisional:
        assert raw==expected.read_bytes()
    print(json.dumps({'status':'PASS','sha256':run.sha256(raw).hexdigest(),
                      'freeze_sha256':h,'reference_compared':not options.provisional}))
    if options.provisional:
        print(raw.decode(),end='')


if __name__=='__main__':
    main()
