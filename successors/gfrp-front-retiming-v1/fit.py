"""Generate and certify a bounded set of active minimax constraints."""

from fractions import Fraction as Q
import importlib.util
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[2]
KERNEL = OWNER/"successors/continuous-growth-v1"
sys.path.insert(0,str(KERNEL))
import model
import simplex

spec = importlib.util.spec_from_file_location("_retiming_basis",OWNER/"successors/rate-sharing-v1/linear.py")
linear = importlib.util.module_from_spec(spec)
spec.loader.exec_module(linear)
sys.path.remove(str(KERNEL))

VARIABLES = ("weight","tilt_positive","tilt_negative","offset_positive","offset_negative","error")
ERROR = {"error":Q(-1)}
TIME = {"weight":Q(-1)}


def bound(name,coefficients,rhs):
    return {"row_id":name,"coefficients":coefficients,"bound":rhs}


def observation(knots,index,sign):
    u,d,g = knots[index]
    coefficients = dict(zip(VARIABLES,(sign*g,-sign*u,sign*u,Q(-sign),Q(sign),Q(-1)),strict=True))
    return bound(f"{sign}:{index}",coefficients,-sign*d)


def residuals(knots,point):
    w = point["weight"]
    slope = point["tilt_positive"]-point["tilt_negative"]
    offset = point["offset_positive"]-point["offset_negative"]
    return [d+w*g-u*slope-offset for u,d,g in knots]


def solve(plan,knots,start=Q(0),cap=None):
    objective = ERROR if cap is None else TIME
    rows = {"last_weight":bound("last_weight",{"weight":Q(1)},Q(1))}
    if start:
        rows["first_weight"] = bound("first_weight",{"weight":Q(-1)},-start)
    if cap is not None:
        rows["error_cap"] = bound("error_cap",{"error":Q(1)},cap)

    def add(i,sign):
        row = observation(knots,i,sign)
        rows[row["row_id"]] = row

    for i in (0,len(knots)//2,len(knots)-1):
        add(i,1)
        add(i,-1)
    failures = []
    for turn in range(plan["max_constraint_updates"]+1):
        certificate = None
        active = list(rows.values())
        for settings in plan["proposal_settings"]:
            try:
                basis = linear.propose(simplex,active,VARIABLES,objective,*settings,plan["max_pivots"])
                certificate = linear.reconstruct(model,VARIABLES,active,objective,basis)
            except (ArithmeticError,AssertionError,ValueError) as error:
                failures.append({"update":turn,"settings":settings,"reason":str(error)})
            else:
                break
        if certificate is None:
            return {"status":"unresolved_basis","refusals":failures,"constraint_updates":turn}
        point,dual = certificate
        values = residuals(knots,point)
        high,low = max(range(len(values)),key=values.__getitem__),min(range(len(values)),key=values.__getitem__)
        error = point["error"]
        if max(values[high],-values[low]) <= error:
            return {"status":"certified","point":point,"dual":[[r["row_id"],r["weight"]] for r in dual],
                    "constraint_updates":turn,"constraints_in_final_subset":len(rows),"refusals":failures,
                    "actual_residual_mm":max(values[high],-values[low])}
        if values[high] > error:
            add(high,1)
        if -values[low] > error:
            add(low,-1)
    return {"status":"update_budget_unresolved","refusals":failures,"constraint_updates":plan["max_constraint_updates"]}
