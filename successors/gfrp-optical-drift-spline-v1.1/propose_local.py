"""Propose splines using sparse local continuity constraints."""

import argparse
from bisect import bisect_right
from fractions import Fraction as Q
from itertools import pairwise

import numpy as np
import scipy
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from run_spline_drift import FREEZE, OUT, bind, first


class Rows:
    def __init__(self):
        self.row,self.col,self.value,self.rhs=[],[],[],[]

    def add(self,terms,rhs):
        for i,v in terms:
            if v:
                self.row.append(len(self.rhs))
                self.col.append(i)
                self.value.append(float(v))
        self.rhs.append(float(rhs))

    def matrix(self, size):
        return coo_matrix((self.value,(self.row,self.col)),shape=(len(self.rhs),size)).tocsr()


def suggest(plan, trial, samples):
    count=len(trial.knots)-1
    dx=trial.actual_knots[1]-trial.actual_knots[0]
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
    for i,j,x in sorted(samples):
        cell=max(0,min(count-1,bisect_right(trial.actual_knots,x)-1))
        u=(x-trial.actual_knots[cell])/dx
        row=[(k*stride+4*cell+t,u**t) for k in range(i,j) for t in range(4)]
        low,high=trial.limits(i,j)
        observed=trial.observed(i,j,x)
        ub.add(row,observed-low-margin)
        ub.add([(k,-v) for k,v in row],high-observed-margin)
    c=np.zeros(last+1)
    c[-1]=1
    solver=plan["solver"]
    r=linprog(c,A_eq=eq.matrix(last+1),b_eq=eq.rhs,A_ub=ub.matrix(last+1),b_ub=ub.rhs,
              bounds=[(None,None)]*last+[(0,None)],method=solver["method"],
              options={"time_limit":solver["seconds_per_proposal"]})
    row={"solver_status":int(r.status),"message":str(r.message),"rows":len(eq.rhs)+len(ub.rhs)}
    if r.success:
        q=Q(plan["local_coefficient_quantum"])
        h=dx/trial.span
        elements=[]
        for k in range(len(trial.frames)-1):
            values=[round(float(v)/float(q))*q for v in r.x[k*stride:(k+1)*stride]]
            a,b,c=values[:3]
            elements.append([a,b/h,c/h**2,*[6*d/h**3 for d in values[3::4]]])
        row["coefficients"]=elements
    return row


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    args=cli.parse_args()
    plan,frame,prior,method=bind()
    first.need(first.digest(FREEZE)==args.freeze_sha256 and first.read(FREEZE)==method
               and plan["solver"]["scipy"]==scipy.__version__ and plan["solver"]["numpy"]==np.__version__,
               "pinned local spline method and existing solver")
    OUT.mkdir()
    mark={"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    first.claim(OUT/"first-attempt.json",mark)
    arms=[]
    for name,shifts in first.candidates(plan,frame,prior):
        trial=first.Trial(plan,frame,shifts)
        a,b=trial.strip
        dx=Q(plan["sampling_step_mm"])
        first.need((b-a)%dx==0,"registered sampling grid")
        points={(i,j,a+k*dx) for i,j in trial.pairs for k in range(int((b-a)/dx)+1)}
        proposals=[]
        for turn in range(plan["maximum_rounds"]):
            record=suggest(plan,trial,points)
            proposals.append(record)
            first.claim(OUT/f"{name}-{turn+1}.json",record)
            if record["solver_status"]!=0:
                print(name,turn+1,record["message"],flush=True)
                break
            proof,cuts=trial.scan(record["coefficients"])
            print(name,turn+1,proof["attained"],float(proof["adjacent_drift_per_mm2_per_1000_cycles"]),flush=True)
            add=set(cuts)-points
            if proof["attained"] or not add:
                break
            points.update(add)
        arms.append({"name":name,"shifts_mm":shifts,"proposals":proposals})
    first.claim(OUT/"proposals.json",arms)
    first.claim(OUT/"study.json",first.result(plan,frame,prior,arms,mark))
    print(first.digest(OUT/"proposals.json"),first.digest(OUT/"study.json"))


if __name__=="__main__":
    main()
