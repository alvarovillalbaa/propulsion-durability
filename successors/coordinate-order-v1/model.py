"""Exact running-drawdown optimum and sharp retrospective finite differences."""
from bisect import bisect_left
from collections import Counter
from fractions import Fraction as Q
import record
import sources
def solve(y):
    if not y or any(type(v) is not int for v in y): raise ValueError('nonempty integer coordinates')
    high=y[0]; high_i=0; D=0; pair=(0,0); prefix=[]
    for j,a in enumerate(y):
        if a>high: high,high_i=a,j
        d=high-a
        if d>D or d==D and (high_i,j)<pair: D,pair=d,(high_i,j)
        prefix.append(high)
    suffix=[0]*len(y); low=y[-1]
    for i in range(len(y)-1,-1,-1): low=min(low,y[i]); suffix[i]=low
    return D,pair,[2*v-D for v in prefix],[2*v+D for v in suffix]
def increment(L,U,i,j):
    if not 0<=i<j<len(L) or len(L)!=len(U): raise ValueError('ordered target indices')
    return max(0,L[j]-U[i]),U[j]-L[i]
def attaining_paths(L,U,i,j):
    c=min(U[i],L[j])
    low=[v if k<i else max(v,c) for k,v in enumerate(L)]
    high=[v if k<j else max(v,U[j]) for k,v in enumerate(L)]
    return low,high
def execute(pin,p,mode):
    parent,parent_tapes=record.parent(); cfg=record.load(record.HERE/'inputs.json'); cohort=sources.cohort(); old_records={r['record_id']:r for r in parent['records']}
    records=[]; fits=[]; screens=[]; tapes=[]; counts=Counter(); all_status=Counter(); comparisons=[]
    for src in cohort:
        rid=src['record_id']; rows=src['rows']; groups=src['groups']; N=[r[0] for r in rows]; y=[r[3] for r in rows]
        if src['source_numeric_sha256']!=old_records[rid]['source_numeric_sha256'] or len(rows)!=len(parent_tapes[rid]): raise ValueError('complete numeric source identity')
        records.append({k:src[k] for k in ['record_id','raw_sha256','source_numeric_sha256']}|{'source_rows':len(rows),'source_blocks':len(groups),
            'negative_coordinates':sum(v<0 for v in y),'adjacent_coordinate_decreases':sum(b<a for a,b in zip(y,y[1:])),
            'negative_supplied_rates':sum(r[4]<0 for r in rows)})
        scopes=[('WHOLE_RECORD',None,0,len(rows))]+[('REPORTED_BLOCK',rows[a][2],a,b) for a,b in groups]; local_D=[]; whole=None
        for kind,block,first,end in scopes:
            D,(left,right),L,U=solve(y[first:end]); epsilon=Q(D,20000); sid=rid+(':whole' if block is None else ':block:'+str(block))
            rate_status=Counter(); tape=[]
            if any(a>b for a,b in zip(L,U)) or any(b<a for a,b in zip(L,L[1:])) or any(b<a for a,b in zip(U,U[1:])): raise ValueError('feasible monotone envelopes')
            for k,i in enumerate(range(first,end)):
                if max(abs(L[k]-2*y[i]),abs(U[k]-2*y[i]))>D: raise ValueError('uniform coordinate box')
                target=bisect_left(N,N[i]+cfg['future_horizon_cycles'],i+1,end); j=target if target<end else -1
                old=parent_tapes[rid][i][2]; expected=old if first==0 and end==len(rows) or old<end else -1
                if j!=expected: raise ValueError('old chronology target parity')
                counts['old_target_index_parities']+=1
                if j<0:
                    a=b=None; status='SOURCE_END_BEFORE_HORIZON' if kind=='WHOLE_RECORD' else 'REPORTED_BLOCK_END_BEFORE_HORIZON'
                else:
                    a,b=increment(L,U,k,j-first); status='FORCED_FLAT' if b==0 else 'ZERO_GROWTH_ATTAINABLE' if a==0 else 'STRICTLY_POSITIVE_FOR_ALL_PATHS'
                    if not 0<=a<=b or N[j]-N[i]<cfg['future_horizon_cycles']: raise ValueError('sharp increment/horizon bounds')
                    counts['sharp_growth_intervals']+=1
                tape.append([i,L[k],U[k],j,a,b]); rate_status[status]+=1; all_status[status]+=1
            demonstrations=[]
            for i in sorted({first,(first+end-1)//2,end-1}):
                k=i-first; j=tape[k][3]
                if j<0: demonstrations.append({'source_index':i,'target_index':None,'status':'HORIZON_UNAVAILABLE'}); continue
                low,high=attaining_paths(L,U,k,j-first); lo,hi=increment(L,U,k,j-first)
                for path in [low,high]:
                    if any(not a<=v<=b for a,v,b in zip(L,path,U,strict=True)) or any(b<a for a,b in zip(path,path[1:])): raise ValueError('attainment path infeasible')
                if (low[j-first]-low[k],high[j-first]-high[k])!=(lo,hi): raise ValueError('attainment endpoints')
                demonstrations.append({'source_index':i,'target_index':j,'status':'BOTH_ENDPOINTS_ATTAINED','minimum_path_sha256':record.digest(low),'maximum_path_sha256':record.digest(high)})
                counts['attaining_pair_paths']+=2; counts['attaining_path_point_checks']+=2*len(L)
            witness={'left_source_index':first+left,'right_source_index':first+right,'left_N':N[first+left],'right_N':N[first+right],
                'left_coordinate_mm':Q(y[first+left],10000),'right_coordinate_mm':Q(y[first+right],10000),
                'crosses_reported_block':rows[first+left][2]!=rows[first+right][2]}
            fits.append({'scope_id':sid,'record_id':rid,'scope_kind':kind,'reported_block':block,'first_source_index':first,'last_source_index':end-1,'source_rows':end-first,
                'maximum_drawdown_mm':Q(D,10000),'minimum_uniform_allowance_mm':epsilon,'critical_pair':witness,
                'pointwise_extrema_sha256':record.digest(list(zip(L,U,strict=True))),'maximum_pointwise_width_mm':Q(max(b-a for a,b in zip(L,U,strict=True)),20000),
                'pointwise_singletons':sum(a==b for a,b in zip(L,U,strict=True)),'rate_statuses':dict(rate_status),'attainment_demonstrations':demonstrations,
                'minimum_attained':True,'retrospective':True,'measurement_uncertainty_calibrated':False})
            for B,label in zip(cfg['allowance_sensitivities_mm'],cfg['allowance_labels'],strict=True):
                screens.append({'scope_id':sid,'allowance_mm':Q(B),'allowance_label':label,'status':'COMPATIBLE_NONDECREASING_WITNESS' if Q(B)>=epsilon else 'REFUTED_BY_CRITICAL_PAIR'})
            tapes.append({'scope_id':sid,'rows':tape}); counts['scope_point_roles']+=len(L); counts['demonstration_anchors']+=len(demonstrations)
            if kind=='WHOLE_RECORD': whole=(D,witness)
            else: local_D.append(D)
        maximum=max(local_D); gap=whole[0]-maximum
        if gap<0: raise ValueError('whole/block constraint nesting')
        comparisons.append({'record_id':rid,'whole_minimum_allowance_mm':Q(whole[0],20000),'largest_block_minimum_allowance_mm':Q(maximum,20000),
            'whole_minus_largest_block_mm':Q(gap,20000),'status':'SAME_MINIMUM_AS_WORST_BLOCK' if gap==0 else 'LARGER_WHOLE_RECORD_MINIMUM','whole_critical_pair_crosses_block':whole[1]['crosses_reported_block']})
    counts.update({'source_records':len(records),'source_rows':sum(r['source_rows'] for r in records),'source_numeric_cells':sum(6*r['source_rows'] for r in records),
        'source_blocks':sum(r['source_blocks'] for r in records),'scope_fits':len(fits),'allowance_screens':len(screens)})
    if (counts['source_rows'],counts['source_blocks'],len(fits),len(screens),counts['scope_point_roles'],counts['old_target_index_parities'])!=(16777,46,48,240,33554,33554): raise ValueError('complete matrix cardinality')
    binding=record.tape(tapes,mode)
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'parent_study_sha256':record.PINS['results/study.json'],'parent_audit_sha256':record.PINS['results/audit.json'],
        'records':records,'scope_fits':fits,'allowance_screens':screens,'whole_block_comparisons':comparisons,'counts':dict(counts),
        'rate_statuses':dict(all_status),'screen_statuses':dict(Counter(s['status'] for s in screens)),'tape':binding,'unit_roles':p['unit_roles'],'limits':p['limits'],
        'new_physical_measurements':0,'new_source_bodies':0,'source_coordinates_replaced':False,'measurement_uncertainty_calibrated':False,
        'nonnegative_absolute_crack_origin_imposed':False,'causal_or_prospective_estimator':False,'physical_healing_or_error_mechanism_identified':False,
        'physical_material_law_identified':False,'native_predictor_admitted':False,'protected_holdout':False,'physical_validation':False,'operating_authority':'none'}
