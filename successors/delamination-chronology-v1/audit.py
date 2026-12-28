"""Separate batch window/target construction, full scores and source subset checks."""
import argparse
from bisect import bisect_left
from collections import Counter
from fractions import Fraction as Q
import hashlib
import json
import sys
import inherited
import record
import scoring

def need(value,label):
    if not value: raise ValueError(label)


def prefix(rows,cutoff,window,api):
    admitted=[r for r in rows if r[0]<=cutoff]; need(admitted and admitted[-1][0]==cutoff,'prefix cutoff differs')
    N=[r[0] for r in admitted]; i=len(admitted)-1; first=i
    while first and admitted[first-1][2]==admitted[i][2]: first-=1
    cl=bisect_left(N,cutoff-window); rl=max(cl,first)
    rate=lambda left: api.direct_rate([(r[0]-cutoff,r[3]-admitted[i][3]) for r in admitted[left:]])
    return [rl,cl,rate(rl),rate(cl),cutoff-admitted[first][0]>=window,cutoff-admitted[0][0]>=window]


def isolation(rows,old_tape,window,api):
    results=[]
    names=['future-coordinate-plus','future-coordinate-minus','future-block','all-source-rate',
        'all-normalized-ratio','all-unused-G','reverse-future-order','append-future']
    for old in old_tape['isolation']:
        index,cutoff=old[:2]; baseline=prefix(rows,cutoff,window,api)
        for mutation,name in enumerate(names):
            altered=[]
            for row in rows:
                item=list(row)
                if mutation<2 and item[0]>cutoff: item[3]+=10000000*(1 if mutation==0 else -1)
                elif mutation==2 and item[0]>cutoff: item[2]+=100000
                elif mutation==3: item[4]=999-17*item[4]
                elif mutation==4: item[5]+=999
                elif mutation==5: item[1]=Q(0)
                altered.append(tuple(item))
            if mutation==6: altered=[r for r in altered if r[0]<=cutoff]+[r for r in reversed(altered) if r[0]>cutoff]
            if mutation==7:
                last=rows[-1]; altered.append((last[0]+10,last[1],last[2]+1,last[3]+10000000,Q(1),Q(1)))
            need(prefix(altered,cutoff,window,api)==baseline,'independent prefix invariance differs:'+name)
        results.append({'row_index':index,'cutoff_cycles':cutoff,'observer_state':baseline,'mutations':names})
    return results


def verify(report,pin,study_sha,supplied_tapes=None):
    p=record.checked(pin); api=inherited.secondary(); api.independent_process()
    need('stream' not in sys.modules,'new primary observer imported')
    _,manifests,old,old_tapes=record.sources()
    need(report['version']==record.VERSION and report['status']=='PASS' and report['freeze_sha256']==pin,'header differs')
    need(report['parent_study_sha256']==record.sha(record.PARENT/'results/study.json') and report['parent_tape_canonical_sha256']==old['tape_sha256'],'parent identity differs')
    need(report['unit_roles']==p['unit_roles'] and report['limits']==p['limits'],'units/limits differ')
    need(report['new_physical_measurements']==0 and report['operating_authority']=='none','measurement/authority claim differs')
    for k in ['protected_holdout','physical_material_law_identified','native_predictor_admitted']: need(report[k] is False,'unsupported claim:'+k)
    tapes=record.read_tape(report['tape']) if supplied_tapes is None else supplied_tapes
    need([r['record_id'] for r in report['records']]==[x['local'] for x in manifests] and len(tapes)==2,'source record coverage differs')
    counts=Counter(); checks=Counter(); expected_tapes=[]
    for given,tape,item,before,legacy in zip(report['records'],tapes,manifests,old['records'],old_tapes,strict=True):
        path=record.PARENT/'source'/item['local']; rows,groups=api.parse(path.read_bytes()); N=[r[0] for r in rows]
        engine=api.Batch(rows,checks); proof=[]
        need(tape['record_id']==item['local'] and len(tape['rows'])==len(rows),'complete tape source coverage differs')
        for segment,(first,end) in enumerate(groups):
            for i in range(first,end):
                cl=bisect_left(N,N[i]-p['window_cycles'],0,i+1); rl=max(first,cl)
                target=bisect_left(N,N[i]+p['future_horizon_cycles'],i+1,len(rows)); target=target if target<len(rows) else -1
                reset,carry=engine.solve(rl,i,i),engine.solve(cl,i,i)
                expected=[rl,cl,target,reset,carry,N[i]-N[first]>=p['window_cycles'],N[i]-N[0]>=p['window_cycles'],segment]
                need(tape['rows'][i]==record.strings(expected),'window/rate/global-target tape differs')
                oldrow=legacy['rows'][i]; oldtarget=target if 0<=target<end else -1
                need([rl,i,record.strings(reset),oldtarget]==[oldrow[0],oldrow[1],oldrow[5],oldrow[4]],'old reset/target subset differs')
                proof.append(expected)
        observed=isolation(rows,legacy,p['window_cycles'],api)
        need(tape['isolation']==record.strings(observed),'complete prefix controls differ')
        result=scoring.summarize(rows,proof,groups,p['window_cycles']); parities=scoring.legacy_parities(result,before)
        numeric,obs=hashlib.sha256(),hashlib.sha256()
        for row in rows:
            numeric.update(record.encoded([row[0],row[1],row[2],Q(row[3],10000),row[4],row[5]]))
            obs.update(record.encoded({'N':row[0],'block':row[2],'coordinate_1e4mm':row[3]}))
        need(numeric.hexdigest()==before['source_numeric_sha256'] and obs.hexdigest()==before['causal_observation_sha256'],'all source numeric/observation identity differs')
        blocks=[{'block_index':j,'block_id':rows[a][2],'first_row':a,'last_row':b-1,'first_N':N[a],'last_N':N[b-1],
            'reported_Gmax_Gc':rows[a][1]} for j,(a,b) in enumerate(groups)]
        transitions=[]
        for j in range(1,len(groups)):
            edge=groups[j][0]; previous,current=rows[edge-1],rows[edge]
            transitions.append({'transition_index':j,'from_block':previous[2],'to_block':current[2],
                'previous_observed_N':previous[0],'next_observed_N':current[0],'unobserved_gap_cycles':current[0]-previous[0],
                'previous_Gmax_Gc':previous[1],'next_Gmax_Gc':current[1],
                'forecast_targets_crossing_this_edge':sum(i<edge<=t[2] for i,t in enumerate(proof)),
                'exact_physical_switch_cycle_known':False})
        expected={'record_id':item['local'],'raw_sha256':record.sha(path),'source_rows':len(rows),
            'source_numeric_sha256':numeric.hexdigest(),'causal_observation_sha256':obs.hexdigest(),
            'blocks':blocks,'transitions':transitions,**result,'legacy_score_parities_checked':parities}
        need(given==record.strings(expected),'complete coverage/score/transition record differs')
        expected_tapes.append({'record_id':item['local'],'rows':proof,'isolation':observed})
        counts.update({'source_rows':len(rows),'source_numeric_cells':6*len(rows),'source_blocks':len(groups),
            'reported_transition_edges':len(transitions),'scheduled_arm_rows':3*len(rows),'score_groups':len(result['scores']),
            'legacy_reset_row_parities':len(rows),'legacy_score_parities':parities,'registered_prefix_cutoffs':len(observed),
            'prefix_mutation_invariances':8*len(observed),'prefix_rate_equalities':16*len(observed)})
        for key in ['SAME_SEGMENT','CROSSES_SEGMENT','SOURCE_END_BEFORE_HORIZON']: counts[key]+=result['coverage'][key]
        checks['independent_numeric_source_cells']+=6*len(rows)
        print(json.dumps({'audited_record':item['local'],'rows':len(rows),'coverage':result['coverage']}),flush=True)
    need(report['counts']==dict(counts),'complete matrix counts differ')
    a=Q(1,50); horizon=Q(p['future_horizon_cycles']); rates=list(map(Q,p['authored_continuation_rates_mm_per_cycle'])); values=[a+r*horizon for r in rates]
    control={'same_observed_prefix':[[0,'0'],[10,'1/100'],[20,'1/50']],
        'cutoff_coordinate_mm':a,'horizon_cycles':horizon,'unannounced_future_rates_mm_per_cycle':rates,
        'possible_target_coordinates_mm':values,'worst_case_point_error_lower_mm':abs(values[1]-values[0])/2,
        'proof':'For any identical-prefix prediction z,max(|z-y1|,|z-y2|)>=|y1-y2|/2.',
        'scope':'AUTHORED_CONTINUATIONS_ONLY','actual_material_error_bound':False}
    need(report['ambiguous_future_control']==record.strings(control),'authored continuation boundary differs')
    raw=record.encoded(expected_tapes)
    need(len(raw)==report['tape']['canonical_bytes'] and record.digest(raw)==report['tape']['canonical_sha256'],'canonical whole tape identity differs')
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'study_sha256':study_sha,
        'counts':dict(checks),'summary':dict(counts),'shared_hash_pinned_numerical_apis_and_score_accumulator':True,
        'primary_observer_imported':False,'formal_proof_checker':False,'physical_validation':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['capture','replay']); parser.add_argument('--freeze-sha256',required=True); parser.add_argument('--study-sha256',required=True); parser.add_argument('--audit-sha256'); a=parser.parse_args()
    need(record.sha(record.HERE/'results/study.json')==a.study_sha256,'external study identity differs')
    if a.mode=='capture': record.exclusive(record.HERE/'results/first-audit-attempt.json',{'freeze_sha256':a.freeze_sha256,'study_sha256':a.study_sha256,'preserve_on_failure':True})
    result=verify(record.load(record.HERE/'results/study.json'),a.freeze_sha256,a.study_sha256); path=record.HERE/'results/audit.json'
    if a.mode=='capture': record.exclusive(path,result)
    elif record.sha(path)!=a.audit_sha256 or path.read_bytes()!=record.encoded(result): raise ValueError('exact independent audit replay differs')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'counts':result['counts'],'summary':result['summary']},sort_keys=True))
