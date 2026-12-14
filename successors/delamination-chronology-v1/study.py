"""All chronological targets, causal paired windows and legacy subset parities."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import hashlib
import json
import inherited
import record
import scoring
import stream


def ambiguous_control(protocol):
    a=Q('1/50'); horizon=Q(protocol['future_horizon_cycles']); rates=list(map(Q,protocol['authored_continuation_rates_mm_per_cycle']))
    targets=[a+r*horizon for r in rates]
    return {'same_observed_prefix':[[0,'0'],[10,'1/100'],[20,'1/50']],
        'cutoff_coordinate_mm':a,'horizon_cycles':horizon,'unannounced_future_rates_mm_per_cycle':rates,
        'possible_target_coordinates_mm':targets,'worst_case_point_error_lower_mm':abs(targets[1]-targets[0])/2,
        'proof':'For any identical-prefix prediction z,max(|z-y1|,|z-y2|)>=|y1-y2|/2.',
        'scope':'AUTHORED_CONTINUATIONS_ONLY','actual_material_error_bound':False}


def execute(pin,p,mode):
    api=inherited.primary(); _,manifests,old,old_tapes=record.sources(); records=[]; tapes=[]; counts=Counter()
    for item,before,old_tape in zip(manifests,old['records'],old_tapes,strict=True):
        path=record.PARENT/'source'/item['local']; rows=api.parse(path.read_bytes()); groups=list(api.blocks(rows))
        proof=stream.calculate(rows,p['window_cycles'],p['future_horizon_cycles'])
        if item['local']!=old_tape['record_id'] or len(rows)!=len(old_tape['rows']): raise ValueError('legacy source/tape alignment differs')
        for segment,(first,end) in enumerate(groups):
            for i in range(first,end):
                rl,cl,target,rate,carry,rm,cm,g=proof[i]; legacy=old_tape['rows'][i]
                expected_target=target if 0<=target<end else -1
                if [rl,i,record.strings(rate),expected_target]!=[legacy[0],legacy[1],legacy[5],legacy[4]]:
                    raise ValueError('legacy reset support/rate/target parity differs')
        observed=stream.isolation(rows,old_tape,p['window_cycles'])
        result=scoring.summarize(rows,proof,groups,p['window_cycles'])
        parities=scoring.legacy_parities(result,before)
        numeric,observations=hashlib.sha256(),hashlib.sha256()
        for N,G,block,y,rate,ratio in rows:
            numeric.update(record.encoded([N,G,block,Q(y,10000),rate,ratio]))
            observations.update(record.encoded({'N':N,'block':block,'coordinate_1e4mm':y}))
        if numeric.hexdigest()!=before['source_numeric_sha256'] or observations.hexdigest()!=before['causal_observation_sha256']:
            raise ValueError('source numeric/observation identity differs')
        blocks=[{'block_index':j,'block_id':rows[a][2],'first_row':a,'last_row':b-1,
            'first_N':rows[a][0],'last_N':rows[b-1][0],'reported_Gmax_Gc':rows[a][1]} for j,(a,b) in enumerate(groups)]
        transitions=[]
        for j in range(1,len(groups)):
            edge=groups[j][0]; prev=rows[edge-1]; current=rows[edge]
            transitions.append({'transition_index':j,'from_block':prev[2],'to_block':current[2],
                'previous_observed_N':prev[0],'next_observed_N':current[0],'unobserved_gap_cycles':current[0]-prev[0],
                'previous_Gmax_Gc':prev[1],'next_Gmax_Gc':current[1],
                'forecast_targets_crossing_this_edge':sum(t[2]>=edge>i for i,t in enumerate(proof)),
                'exact_physical_switch_cycle_known':False})
        records.append({'record_id':item['local'],'raw_sha256':record.sha(path),'source_rows':len(rows),
            'source_numeric_sha256':numeric.hexdigest(),'causal_observation_sha256':observations.hexdigest(),
            'blocks':blocks,'transitions':transitions,**result,'legacy_score_parities_checked':parities})
        tapes.append({'record_id':item['local'],'rows':proof,'isolation':observed})
        counts.update({'source_rows':len(rows),'source_numeric_cells':6*len(rows),'source_blocks':len(groups),
            'reported_transition_edges':len(transitions),'scheduled_arm_rows':3*len(rows),'score_groups':len(result['scores']),
            'legacy_reset_row_parities':len(rows),'legacy_score_parities':parities,'registered_prefix_cutoffs':len(observed),
            'prefix_mutation_invariances':8*len(observed),'prefix_rate_equalities':16*len(observed)})
        for key in ['SAME_SEGMENT','CROSSES_SEGMENT','SOURCE_END_BEFORE_HORIZON']:
            counts[key]+=result['coverage'][key]
        print(json.dumps({'record':item['local'],'coverage':result['coverage'],'legacy_score_parities':parities}),flush=True)
    binding=record.tape(tapes,mode)
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,
        'parent_study_sha256':record.sha(record.PARENT/'results/study.json'),'parent_tape_canonical_sha256':old['tape_sha256'],
        'records':records,'counts':dict(counts),'tape':binding,'ambiguous_future_control':ambiguous_control(p),
        'unit_roles':p['unit_roles'],'limits':p['limits'],'new_physical_measurements':0,'protected_holdout':False,
        'physical_material_law_identified':False,'native_predictor_admitted':False,'operating_authority':'none'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['capture','replay']); parser.add_argument('--freeze-sha256',required=True); parser.add_argument('--study-sha256'); a=parser.parse_args()
    p=record.checked(a.freeze_sha256)
    if a.mode=='capture': record.exclusive(record.HERE/'results/first-study-attempt.json',{'freeze_sha256':a.freeze_sha256,'preserve_on_failure':True})
    result=execute(a.freeze_sha256,p,a.mode); path=record.HERE/'results/study.json'
    if a.mode=='capture': record.exclusive(path,result)
    elif record.sha(path)!=a.study_sha256 or path.read_bytes()!=record.encoded(result): raise ValueError('exact primary replay differs')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'counts':result['counts']},sort_keys=True))
