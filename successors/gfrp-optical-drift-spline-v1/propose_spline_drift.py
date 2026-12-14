"""Use the existing numerical environment to propose exact-checkable corrections."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise

import numpy as np
import scipy
from scipy.optimize import linprog

from run_spline_drift import (FREEZE, OUT, Trial, bind, candidates, claim, digest,
                             load_method, need, pair_key, result)
from run_stationary_warp import basis


def suggest(plan, trial, samples):
    stride = len(trial.knots)+2
    drift_column = (len(trial.frames)-1)*stride
    margin = Q(plan["sample_padding_mm"])
    matrix, bounds = [], []
    for k,(a,b) in enumerate(pairwise(trial.cycles)):
        elapsed = (b-a)/1000
        for i in range(3,stride):
            for sign in (-1,1):
                row = [0.0]*(drift_column+1)
                row[k*stride+i] = sign
                row[drift_column] = -elapsed
                matrix.append(row)
                bounds.append(0)
    for i,j,x in sorted(samples):
        t = trial.normal(x)
        row = np.zeros(drift_column+1)
        local = [float(v) for v in (1,t,t*t,*basis(trial.knots,t))]
        row[i*stride:j*stride] = local*(j-i)
        lo,hi = trial.limits(i,j)
        observed = trial.observed(i,j,x)
        matrix.extend((row,-row))
        bounds.extend((float(observed-lo-margin),float(hi-observed-margin)))
    c = np.zeros(drift_column+1)
    c[-1] = 1
    solved = linprog(c,A_ub=np.asarray(matrix),b_ub=np.asarray(bounds),
                     bounds=[(None,None)]*drift_column+[(0,None)],method=plan["solver"]["method"],
                     options={"time_limit": plan["solver"]["seconds_per_proposal"]})
    r={"solver_status":int(solved.status),"message":str(solved.message),"rows":len(bounds)}
    if solved.success:
        q = Q(plan["coefficient_quantum"])
        r["coefficients"] = [[round(float(v)/float(q))*q for v in solved.x[a:a+stride]]
                             for a in range(0,drift_column,stride)]
    return r


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    args=cli.parse_args()
    plan,frame,prior,method=bind()
    need(load_method(args.freeze_sha256)==method and plan["solver"]["scipy"]==scipy.__version__
         and plan["solver"]["numpy"]==np.__version__,"same frozen method and existing solver")
    mark={"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    OUT.mkdir()
    claim(OUT/"first-attempt.json",mark)
    arms=[]
    for name,shifts in candidates(plan,frame,prior):
        trial=Trial(plan,frame,shifts)
        left,right=trial.strip
        dx=Q(plan["sampling_step_mm"])
        need((right-left)%dx==0,"registered sampling grid")
        samples={(i,j,left+k*dx) for i,j in trial.pairs for k in range(int((right-left)/dx)+1)}
        proposals=[]
        for turn in range(plan["maximum_rounds"]):
            record=suggest(plan,trial,samples)
            proposals.append(record)
            claim(OUT/f"{name}-{turn+1}.json",record)
            if record["solver_status"]!=0:
                print(name,turn+1,record["message"],flush=True)
                break
            checked,cuts=trial.scan(record["coefficients"])
            print(name,turn+1,checked["attained"],float(checked["adjacent_drift_per_mm2_per_1000_cycles"]),flush=True)
            add=set(cuts)-samples
            if checked["attained"] or not add:
                break
            samples.update(add)
        arms.append({"name":name,"shifts_mm":shifts,"proposals":proposals})
    claim(OUT/"proposals.json",arms)
    claim(OUT/"study.json",result(plan,frame,prior,arms,mark))
    print(digest(OUT/"proposals.json"),digest(OUT/"study.json"))


if __name__=="__main__":
    main()
