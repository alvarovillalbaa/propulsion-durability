"""Exact bounded-growth minimax frontier and full minimal attaining paths."""
from fractions import Fraction as F


def drawdown(A):
    best=0;pair=(0,0);high=A[0];index=0
    for j,y in enumerate(A):
        if y>high:high,index=y,j
        value=high-y
        if value>best or value==best and (index,j)<pair:best,pair=value,(index,j)
    return best,pair


def line(kind,i,j,N,A,D):
    return {'kind':kind,'left_index':i,'right_index':j,
            'intercept_mm':F(D if kind=='DRAW_DOWN' else A[j]-A[i],20000),
            'slope_cycles':F(0) if kind=='DRAW_DOWN' else -F(N[j]-N[i])/2}


def value(plane,v):return F(plane['intercept_mm'])+F(plane['slope_cycles'])*v


def oracle(N,A,v,D=None):
    v=F(v)
    if v<0 or not A or len(N)!=len(A) or any(b<=a for a,b in zip(N,N[1:])):raise ValueError('ordered nonempty source/rate domain')
    d,pair=drawdown(A) if D is None else D;active=line('DRAW_DOWN',*pair,N,A,d);best=F(d,20000)
    low=F(A[0])-10000*v*N[0];index=0
    for j in range(1,len(A)):
        current=F(A[j])-10000*v*N[j];candidate=(current-low)/20000
        if candidate>best or candidate==best and active['kind']=='RISE_CAP' and (index,j)<(active['left_index'],active['right_index']):
            best=candidate;active=line('RISE_CAP',index,j,N,A,d)
        if current<low:low,index=current,j
    return {'rate_cap_mm_per_cycle':v,'minimum_allowance_mm':best,'active_constraint':active}


def frontier(N,A,maximum=512):
    if not A or len(N)!=len(A) or any(b<=a for a,b in zip(N,N[1:])):raise ValueError('ordered nonempty frontier source')
    D=drawdown(A);V=max([F(0)]+[max(F(0),F(b-a,10000)/(y-x)) for x,y,a,b in zip(N,N[1:],A,A[1:])]);cache={};segments=[]
    def get(v):
        if v not in cache:cache[v]=oracle(N,A,v,D)
        return cache[v]
    first=get(F(0));last=get(V)
    def exact(a,b,active):
        if a<b:segments.append({'start_rate':a,'end_rate':b,'status':'EXACT_AFFINE','active_constraint':active,'maximum_gap_mm':F(0)})
    def visit(a,b,pa,pb):
        if a==b:return
        ba,ma=F(pa['intercept_mm']),F(pa['slope_cycles']);bb,mb=F(pb['intercept_mm']),F(pb['slope_cycles'])
        if ma==mb:
            if ba!=bb:raise ValueError('parallel supports disagree')
            exact(a,b,pa);return
        if ma>mb:raise ValueError('convex support slope order')
        x=(ba-bb)/(mb-ma)
        if not a<=x<=b:raise ValueError('support intersection outside interval')
        if x==a:exact(a,b,pb);return
        if x==b:exact(a,b,pa);return
        if x not in cache and len(cache)>=maximum:
            ya,yb=value(pa,a),value(pb,b);m=(yb-ya)/(b-a);chord={'intercept_mm':ya-m*a,'slope_cycles':m}
            segments.append({'start_rate':a,'end_rate':b,'status':'UNRESOLVED_CONVEX_BOUNDS','lower_supports':[pa,pb],'upper_chord':chord,'maximum_gap_mm':value(chord,x)-value(pa,x)});return
        result=get(x);actual=result['minimum_allowance_mm']
        if actual==value(pa,x):exact(a,x,pa);exact(x,b,pb)
        elif actual>value(pa,x):visit(a,x,pa,result['active_constraint']);visit(x,b,result['active_constraint'],pb)
        else:raise ValueError('oracle below global support')
    visit(F(0),V,first['active_constraint'],last['active_constraint'])
    merged=[]
    for s in segments:
        if merged and s['status']==merged[-1]['status']=='EXACT_AFFINE' and s['start_rate']==merged[-1]['end_rate'] and all(s['active_constraint'][k]==merged[-1]['active_constraint'][k] for k in ['intercept_mm','slope_cycles']):merged[-1]['end_rate']=s['end_rate']
        else:merged.append(s)
    closed=all(s['status']=='EXACT_AFFINE' for s in merged)
    return {'Vmax_mm_per_cycle':V,'monotone_floor_mm':F(D[0],20000),'drawdown_constraint':line('DRAW_DOWN',*D[1],N,A,D[0]),
            'zero_cap_minimum_mm':first['minimum_allowance_mm'],'queries':[cache[x] for x in sorted(cache)],'oracle_calls':len(cache),
            'segments':merged,'tail_start_rate':V,'tail_allowance_mm':F(D[0],20000),'complete_nonnegative_rate_domain_covered':True,
            'exact_frontier_closed':closed,'unresolved_intervals':sum(s['status']!='EXACT_AFFINE' for s in merged)}


def path(N,A,v,e):
    v,e=F(v),F(e);n=len(A);suffix=[F(0)]*n;current=None
    for i in range(n-1,-1,-1):
        x=F(A[i],10000)-v*N[i];current=x if current is None else max(current,x);suffix[i]=current
    high=None;z=[]
    for i,y in enumerate(A):
        high=F(y,10000) if high is None else max(high,F(y,10000));z.append(max(high,v*N[i]+suffix[i])-e)
    if any(abs(x-F(y,10000))>e for x,y in zip(z,A,strict=True)) or any(not 0<=b-a<=v*(t-s) for a,b,s,t in zip(z,z[1:],N,N[1:])):raise ValueError('attaining path violates boxes/rate')
    return z


def inverse(curve,budget):
    budget=F(budget);floor=F(curve['monotone_floor_mm'])
    if budget<0:raise ValueError('nonnegative allowance budget')
    if budget<floor:return {'status':'INFEASIBLE_ANY_RATE','minimum_rate_mm_per_cycle':None,'lower_witness_constraint':curve['drawdown_constraint']}
    if budget>=F(curve['zero_cap_minimum_mm']):return {'status':'EXACT_MINIMUM_RATE','minimum_rate_mm_per_cycle':F(0),'lower_witness_constraint':None}
    if not curve['exact_frontier_closed']:return {'status':'UNRESOLVED_RATE_FRONTIER','minimum_rate_mm_per_cycle':None,'lower_witness_constraint':None}
    for s in curve['segments']:
        active=s['active_constraint'];left,right=map(F,[s['start_rate'],s['end_rate']]);slope=F(active['slope_cycles'])
        if slope<0 and value(active,left)>=budget>=value(active,right):
            v=(budget-F(active['intercept_mm']))/slope
            return {'status':'EXACT_MINIMUM_RATE','minimum_rate_mm_per_cycle':v,'lower_witness_constraint':active}
    raise ValueError('complete frontier did not invert feasible budget')
