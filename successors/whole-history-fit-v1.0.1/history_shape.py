"""Directed normalized timing shapes,compactifying all real surface powers."""
from fractions import Fraction as Q
from functools import lru_cache
import history_records as record

numeric=record.module('_history_parent_numeric',record.PARENT/'numeric.py')
X=[Q(1),Q(2),Q(5),Q(10),Q(25)]

def integer_power_five(z):
    n,d=z.numerator,z.denominator;k=0
    while n>1 and n%5==0:n//=5;k+=1
    while d>1 and d%5==0:d//=5;k-=1
    return k if n==d==1 else None

@lru_cache(maxsize=8192)
def point(u):
    u=Q(u);assert 0<=u<=1
    if u==0:return tuple((Q(x),Q(x)) for x in [0,1,1,1,1])
    if u==1:return tuple((Q(x),Q(x)) for x in [0,0,0,0,1])
    guard=Q(1,2**64)
    if u!=Q(1,2) and abs(u-Q(1,2))<guard:
        left,right=point(Q(1,2)-guard),point(Q(1,2)+guard)
        return ((Q(0),Q(0)),(right[1][0],left[1][1]),(1-u,1-u),(right[3][0],left[3][1]),(Q(1),Q(1)))
    z=u/(1-u);integer=integer_power_five(z)
    if integer is not None:s0=s1=Q(integer)
    else:s0,s1=map(Q,numeric.div(numeric.log(z),numeric.log(5)))
    result=[(Q(0),Q(0))]
    for x in X[1:4]:
        if x==5:result.append((1-u,1-u));continue
        lo=numeric.ratio(s1,1,x,1,25)[0];hi=numeric.ratio(s0,1,x,1,25)[1]
        result.append((max(Q(0),lo),min(Q(1),hi)))
    return tuple(result+[(Q(1),Q(1))])

def box(a,b):
    assert 0<=a<=b<=1;left,right=point(a),point(b)
    return [(r[0],l[1]) for l,r in zip(left,right,strict=True)]
