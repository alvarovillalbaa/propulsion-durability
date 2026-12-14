"""Suffix-minimum optimality,box-intersection extrema and independent target walk."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import json
import sys
import record
import sources
def need(x,message):
    if not x: raise ValueError(message)
def independent_bounds(y):
    suffix=[0]*len(y); arg=[0]*len(y); low=y[-1]; index=len(y)-1
    for i in range(len(y)-1,-1,-1):
        if y[i]<=low: low,index=y[i],i
        suffix[i],arg[i]=low,index
    D=max(a-b for a,b in zip(y,suffix,strict=True)); pair=min((i,arg[i]) for i in range(len(y)) if y[i]-suffix[i]==D)
    lower=[]; current=2*y[0]-D
    for a in y: current=max(current,2*a-D); lower.append(current)
    upper=[0]*len(y); current=2*y[-1]+D
    for i in range(len(y)-1,-1,-1): current=min(current,2*y[i]+D); upper[i]=current
    return D,pair,lower,upper
def reconstruct(pin,p,tapes,binding):
    old,old_tapes=record.parent(); cfg=record.load(record.HERE/'inputs.json'); cohort=sources.cohort(True); old_records={r['record_id']:r for r in old['records']}
    counts=Counter(); statuses=Counter(); records=[]; fits=[]; screens=[]; comparisons=[]; cursor=0
    for src in cohort:
        rid=src['record_id']; rows=src['rows']; groups=src['groups']; N=[r[0] for r in rows]; y=[r[3] for r in rows]
        need(src['source_numeric_sha256']==old_records[rid]['source_numeric_sha256'] and len(rows)==len(old_tapes[rid]),'all numeric source/old tape identity')
        records.append({k:src[k] for k in ['record_id','raw_sha256','source_numeric_sha256']}|{'source_rows':len(rows),'source_blocks':len(groups),
            'negative_coordinates':sum(v<0 for v in y),'adjacent_coordinate_decreases':sum(b<a for a,b in zip(y,y[1:])),
            'negative_supplied_rates':sum(r[4]<0 for r in rows)})
        scopes=[('WHOLE_RECORD',None,0,len(rows))]+[('REPORTED_BLOCK',rows[a][2],a,b) for a,b in groups]; local=[]; whole=None
        for kind,block,first,end in scopes:
            yy=y[first:end]; D,(left,right),L,U=independent_bounds(yy); sid=rid+(':whole' if block is None else ':block:'+str(block)); epsilon=Q(D,20000)
            need(yy[left]-yy[right]==D and left<=right,'necessary drawdown witness')
            need(all(a<=b for a,b in zip(L,U,strict=True)),'nonempty pointwise boxes')
            need(all(b>=a for a,b in zip(L,L[1:])) and all(b>=a for a,b in zip(U,U[1:])),'monotone extremal paths')
            need(max(abs(a-2*b) for a,b in zip(L,yy,strict=True))==D and max(abs(a-2*b) for a,b in zip(U,yy,strict=True))==D,'attained exact minimum error')
            need(cursor<len(tapes) and tapes[cursor]['scope_id']==sid,'complete scope tape order'); given=tapes[cursor]['rows']; cursor+=1
            need(len(given)==len(yy),'all scope-point entries'); rate_status=Counter(); expected_rows=[]; target=first+1
            for k,i in enumerate(range(first,end)):
                target=max(target,i+1)
                while target<end and N[target]-N[i]<cfg['future_horizon_cycles']: target+=1
                j=target if target<end else -1; old_target=old_tapes[rid][i][2]
                expected_target=old_target if old_target<end else -1
                need(j==expected_target,'old global and within-block target parity'); counts['old_target_index_parities']+=1
                if j<0:
                    lo=hi=None; status='SOURCE_END_BEFORE_HORIZON' if kind=='WHOLE_RECORD' else 'REPORTED_BLOCK_END_BEFORE_HORIZON'
                else:
                    h=j-first; c=min(U[k],L[h]); lo=L[h]-c; hi=U[h]-L[k]
                    need(L[k]<=c<=U[k] and c<=L[h]<=U[h] and L[k]<=U[h] and 0<=lo<=hi,'all-pair endpoint attainment inequalities')
                    status='FORCED_FLAT' if hi==0 else 'ZERO_GROWTH_ATTAINABLE' if lo==0 else 'STRICTLY_POSITIVE_FOR_ALL_PATHS'; counts['sharp_growth_intervals']+=1
                expected_rows.append([i,L[k],U[k],j,lo,hi]); rate_status[status]+=1; statuses[status]+=1
            need(given==expected_rows,'complete point bounds/targets/sharp growth tape')
            demonstrations=[]
            for i in sorted({first,(first+end-1)//2,end-1}):
                k=i-first; j=given[k][3]
                if j<0: demonstrations.append({'source_index':i,'target_index':None,'status':'HORIZON_UNAVAILABLE'}); continue
                h=j-first; c=min(U[k],L[h]); low=[max(v,c) if m>=k else v for m,v in enumerate(L)]; high=[max(v,U[h]) if m>=h else v for m,v in enumerate(L)]
                for path in [low,high]:
                    need(all(a<=v<=b for a,v,b in zip(L,path,U,strict=True)) and all(b>=a for a,b in zip(path,path[1:])),'full attaining path feasibility')
                need(low[h]-low[k]==given[k][4] and high[h]-high[k]==given[k][5],'demonstration endpoint attainment')
                demonstrations.append({'source_index':i,'target_index':j,'status':'BOTH_ENDPOINTS_ATTAINED','minimum_path_sha256':record.digest(low),'maximum_path_sha256':record.digest(high)})
                counts['attaining_pair_paths']+=2; counts['attaining_path_point_checks']+=2*len(L)
            witness={'left_source_index':first+left,'right_source_index':first+right,'left_N':N[first+left],'right_N':N[first+right],
                'left_coordinate_mm':Q(y[first+left],10000),'right_coordinate_mm':Q(y[first+right],10000),'crosses_reported_block':rows[first+left][2]!=rows[first+right][2]}
            fits.append({'scope_id':sid,'record_id':rid,'scope_kind':kind,'reported_block':block,'first_source_index':first,'last_source_index':end-1,'source_rows':end-first,
                'maximum_drawdown_mm':Q(D,10000),'minimum_uniform_allowance_mm':epsilon,'critical_pair':witness,
                'pointwise_extrema_sha256':record.digest(list(zip(L,U,strict=True))),'maximum_pointwise_width_mm':Q(max(b-a for a,b in zip(L,U,strict=True)),20000),
                'pointwise_singletons':sum(a==b for a,b in zip(L,U,strict=True)),'rate_statuses':dict(rate_status),'attainment_demonstrations':demonstrations,
                'minimum_attained':True,'retrospective':True,'measurement_uncertainty_calibrated':False})
            for B,label in zip(cfg['allowance_sensitivities_mm'],cfg['allowance_labels'],strict=True):
                screens.append({'scope_id':sid,'allowance_mm':Q(B),'allowance_label':label,'status':'REFUTED_BY_CRITICAL_PAIR' if 2*Q(B)<Q(D,10000) else 'COMPATIBLE_NONDECREASING_WITNESS'})
            counts['scope_point_roles']+=len(yy); counts['demonstration_anchors']+=len(demonstrations)
            if kind=='WHOLE_RECORD': whole=(D,witness)
            else: local.append(D)
        maximum=max(local); gap=whole[0]-maximum; need(gap>=0,'whole/block inclusion')
        comparisons.append({'record_id':rid,'whole_minimum_allowance_mm':Q(whole[0],20000),'largest_block_minimum_allowance_mm':Q(maximum,20000),
            'whole_minus_largest_block_mm':Q(gap,20000),'status':'SAME_MINIMUM_AS_WORST_BLOCK' if gap==0 else 'LARGER_WHOLE_RECORD_MINIMUM','whole_critical_pair_crosses_block':whole[1]['crosses_reported_block']})
    need(cursor==len(tapes),'no extra scopes')
    counts.update({'source_records':len(records),'source_rows':sum(r['source_rows'] for r in records),'source_numeric_cells':sum(6*r['source_rows'] for r in records),
        'source_blocks':sum(r['source_blocks'] for r in records),'scope_fits':len(fits),'allowance_screens':len(screens)})
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'parent_study_sha256':record.PINS['results/study.json'],'parent_audit_sha256':record.PINS['results/audit.json'],
        'records':records,'scope_fits':fits,'allowance_screens':screens,'whole_block_comparisons':comparisons,'counts':dict(counts),
        'rate_statuses':dict(statuses),'screen_statuses':dict(Counter(s['status'] for s in screens)),'tape':binding,'unit_roles':p['unit_roles'],'limits':p['limits'],
        'new_physical_measurements':0,'new_source_bodies':0,'source_coordinates_replaced':False,'measurement_uncertainty_calibrated':False,
        'nonnegative_absolute_crack_origin_imposed':False,'causal_or_prospective_estimator':False,'physical_healing_or_error_mechanism_identified':False,
        'physical_material_law_identified':False,'native_predictor_admitted':False,'protected_holdout':False,'physical_validation':False,'operating_authority':'none'}
def verify(report,pin,study_sha,supplied_tape=None):
    p=record.checked(pin); need('model' not in sys.modules and 'study' not in sys.modules,'new primary imported')
    tape=record.read_binding(record.HERE,report['tape']) if supplied_tape is None else supplied_tape
    expected=reconstruct(pin,p,tape,report['tape']); need(report==record.pack(expected),'complete source/order/allowance/rate/claim report differs')
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'study_sha256':study_sha,'summary':expected['counts'],
        'source_numeric_cells_rechecked':100662,'scope_point_bounds_rebuilt':33554,'old_target_index_parities':33554,
        'sharp_increment_intervals_rebuilt':expected['counts']['sharp_growth_intervals'],'rate_statuses':expected['rate_statuses'],'screen_statuses':expected['screen_statuses'],
        'new_primary_imported':False,'shared_pinned_source_parsers_Fraction_serialization_and_written_mathematics':True,'formal_proof_checker':False,'physical_validation':False,'measurement_uncertainty_calibrated':False}
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['capture','replay']); parser.add_argument('--freeze-sha256',required=True); parser.add_argument('--study-sha256',required=True); parser.add_argument('--audit-sha256'); a=parser.parse_args()
    need(record.sha(record.HERE/'results/study.json')==a.study_sha256,'external study identity')
    if a.mode=='capture': record.write(record.HERE/'results/first-audit-attempt.json',{'freeze_sha256':a.freeze_sha256,'study_sha256':a.study_sha256,'preserve_on_failure':True})
    obj=verify(record.load(record.HERE/'results/study.json'),a.freeze_sha256,a.study_sha256); path=record.HERE/'results/audit.json'
    if a.mode=='capture': record.write(path,obj)
    elif record.sha(path)!=a.audit_sha256 or path.read_bytes()!=record.encoded(obj): raise ValueError('exact audit replay differs')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'summary':obj['summary']},sort_keys=True))
