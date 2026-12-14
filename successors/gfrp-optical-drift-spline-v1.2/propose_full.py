"""Construct a numerical proposal with every literal interval constrained."""

import argparse
from bisect import bisect_right
from fractions import Fraction as Q
from itertools import pairwise
import sys

import numpy as np
import scipy
from scipy.optimize import linprog

from run_spline_drift import FREEZE, OUT, PRIOR, bind, evaluate, first
sys.path.insert(0,str(PRIOR))
from propose_local import Rows


def suggest(plan, trial):
    knots=trial.actual_knots
    count=len(knots)-1
    dx=knots[1]-knots[0]
    stride=4*count
    last=stride*(len(trial.frames)-1)
    eq,ub=Rows(),Rows()
    for k,(a,b) in enumerate(pairwise(trial.cycles)):
        coeff=Q(b-a,1000)*dx**3/6
        for i in range(count):
            col=k*stride+4*i
            for sign in (-1,1):
                ub.add(((col+3,sign),(last,-coeff)),0)
            if i+1<count:
                eq.add(((col,1),(col+1,1),(col+2,1),(col+3,1),(col+4,-1)),0)
                eq.add(((col+1,1),(col+2,2),(col+3,3),(col+5,-1)),0)
                eq.add(((col+2,1),(col+3,3),(col+6,-1)),0)
    margin=Q(plan["sample_padding_mm"])
    for (i,j),nodes in trial.base.items():
        low,high=trial.limits(i,j)
        for (x,y),(z,w) in pairwise(nodes):
            cell=bisect_right(knots,x)-1
            u,v=(x-knots[cell])/dx,(z-knots[cell])/dx
            first.need(0<=u<v<=1,"literal interval within a local spline segment")
            h=(v-u)/3
            left,right=(1,u,u*u,u**3),(1,v,v*v,v**3)
            controls=(left,(1,u+h,u*u+2*u*h,u**3+3*u*u*h),
                      (1,v-h,v*v-2*v*h,v**3-3*v*v*h),right)
            for shape,observed in zip(controls,(y,(2*y+w)/3,(y+2*w)/3,w),strict=True):
                row=[(k*stride+4*cell+t,c) for k in range(i,j) for t,c in enumerate(shape)]
                ub.add(row,observed-low-margin)
                ub.add([(k,-v) for k,v in row],high-observed-margin)
    c=np.zeros(last+1)
    c[-1]=1
    solver=plan["solver"]
    r=linprog(c,A_eq=eq.matrix(last+1),b_eq=eq.rhs,A_ub=ub.matrix(last+1),b_ub=ub.rhs,
              bounds=[(None,None)]*last+[(0,None)],method=solver["method"],
              options={"time_limit":plan["proposal_seconds"]})
    row={"solver_status":int(r.status),"message":str(r.message),"rows":len(eq.rhs)+len(ub.rhs)}
    if r.success:
        q=Q(plan["local_coefficient_quantum"])
        h=dx/trial.span
        terms=[]
        for k in range(len(trial.frames)-1):
            values=[round(float(v)/float(q))*q for v in r.x[k*stride:(k+1)*stride]]
            a,b,c=values[:3]
            terms.append([a,b/h,c/h**2,*[6*d/h**3 for d in values[3::4]]])
        row["coefficients"]=terms
    return row


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    args=cli.parse_args()
    plan,frame,prior,method=bind()
    first.need(first.digest(FREEZE)==args.freeze_sha256 and first.read(FREEZE)==method
               and plan["solver"]["numpy"]==np.__version__ and plan["solver"]["scipy"]==scipy.__version__,
               "pinned continuous constraints and existing solver")
    OUT.mkdir()
    mark={"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    first.claim(OUT/"first-attempt.json",mark)
    shifts=frame[-1]["pair_witness_then_second_shift"]
    record=suggest(plan,first.Trial(plan,frame,shifts))
    print(record["solver_status"],record["rows"],record["message"],flush=True)
    first.claim(OUT/"archived-1.json",record)
    archive=[{"name":"archived","shifts_mm":shifts,"proposals":[record]}]
    first.claim(OUT/"proposals.json",archive)
    first.claim(OUT/"study.json",evaluate(plan,frame,prior,archive,mark))
    print(first.digest(OUT/"proposals.json"),first.digest(OUT/"study.json"))


if __name__=="__main__":
    main()
