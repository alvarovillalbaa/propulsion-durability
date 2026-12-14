"""Separate rational interval arithmetic with Decimal160 integral evaluations."""
from decimal import Decimal as D,localcontext,ROUND_FLOOR,ROUND_CEILING
from fractions import Fraction as Q
from functools import lru_cache

def add(a,b):return a[0]+b[0],a[1]+b[1]
def sub(a,b):return a[0]-b[1],a[1]-b[0]
def mul(a,b):
    values=[x*y for x in a for y in b];return min(values),max(values)
def div(a,b):
    assert not b[0]<=0<=b[1];values=[x/y for x in a for y in b];return min(values),max(values)
def trans(q,name):
    q=Q(q)
    with localcontext() as ctx:
        ctx.prec=160;ctx.rounding=ROUND_FLOOR;a=D(q.numerator)/D(q.denominator)
        ctx.rounding=ROUND_CEILING;b=D(q.numerator)/D(q.denominator)
        return Q(getattr(a,name)().next_minus()),Q(getattr(b,name)().next_plus())

@lru_cache(maxsize=16)
def log(q):return trans(q,'ln')

def integral(x,s):
    if s==0:return log(x)
    exponent=mul((s,s),log(x));low=trans(exponent[0],'exp')[0];high=trans(exponent[1],'exp')[1]
    return div((low-1,high-1),(s,s))

def exact_five_power(z):
    if z<1:
        value=exact_five_power(1/z);return None if value is None else -value
    power=Q(1);k=0
    while power<z and k<2048:power*=5;k+=1
    return k if power==z else None

@lru_cache(maxsize=8192)
def point(u):
    u=Q(u);assert 0<=u<=1
    if u==0:return [(Q(x),Q(x)) for x in [0,1,1,1,1]]
    if u==1:return [(Q(x),Q(x)) for x in [0,0,0,0,1]]
    guard=Q(1,2**100)
    if u!=Q(1,2) and abs(u-Q(1,2))<guard:
        left,right=point(Q(1,2)-guard),point(Q(1,2)+guard)
        return [(Q(0),Q(0)),(right[1][0],left[1][1]),(1-u,1-u),(right[3][0],left[3][1]),(Q(1),Q(1))]
    z=u/(1-u);integer=exact_five_power(z)
    if integer is None:s0,s1=div(log(z),log(5))
    else:s0=s1=Q(integer)
    out=[(Q(0),Q(0))]
    for x in [Q(2),Q(5),Q(10)]:
        if x==5:out.append((1-u,1-u));continue
        if integer is not None and integer!=0:
            v=(x**integer-1)/(Q(25)**integer-1);out.append((v,v));continue
        lo=div(integral(x,s1),integral(Q(25),s1))[0];hi=div(integral(x,s0),integral(Q(25),s0))[1]
        out.append((max(Q(0),lo),min(Q(1),hi)))
    return out+[(Q(1),Q(1))]

def enclosed_shape(submitted,a,b):
    assert 0<=a<=b<=1 and len(submitted)==5
    left,right=point(a),point(b);out=[]
    for bounds,l,r in zip(submitted,left,right,strict=True):
        low,high=map(Q,bounds);assert 0<=low<=r[0]<=l[1]<=high<=1;out.append((low,high))
    assert out[0]==(0,0) and out[4]==(1,1) and out[2]==(1-b,1-a)
    return out
