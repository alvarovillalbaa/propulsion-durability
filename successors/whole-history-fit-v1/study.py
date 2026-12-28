"""Whole-history surface timing diagnostics with sealed first outcomes."""
import argparse
from collections import Counter
import time
import history_records as record
import history_model as model

def execute(pin,p,state):
    cases=[];proofs=[];began=time.monotonic()
    for i,row in enumerate(record.source_rows()):
        state['record_id']=row['record_id'];tokens=[row['source_fields'][k]['token'] for k in record.FIELDS];statuses=[row['source_fields'][k]['status'] for k in record.FIELDS]
        eligible=all(status=='REPORTED_VALUE' for status in statuses);fit=None;status='INCOMPLETE_REPORTED_HISTORY'
        if eligible:
            fit=model.fit(tokens,p);proof=fit.pop('lower_proof');fit['lower_proof_index']=None
            if proof is not None:fit['lower_proof_index']=len(proofs);proofs.append({'case_index':i,'proof':proof})
            status=fit['status']
        cases.append({'record_id':row['record_id'],'source_cycle_tokens':tokens,'source_reach_statuses':statuses,'source_life_status':row['source_fields']['Nf_cycles']['status'],
            'eligible':eligible,'status':status,'fit':fit})
        if time.monotonic()-began>p['phase_wall_seconds']:raise TimeoutError('phase cap')
    good=[c for c in cases if c['eligible']];raw=record.encoded(proofs)
    counts={'source_rows':43,'complete_histories':len(good),'incomplete_histories':43-len(good),'statuses':dict(Counter(c['status'] for c in cases)),
        'positive_adjustment_lower_bounds':sum(c['fit']['positive_adjustment_lower_bound'] for c in good),'lower_proof_kinds':dict(Counter(x['proof']['kind'] for x in proofs)),
        'oracle_unknown_calls':sum(c['fit']['oracle_calls'].get('UNKNOWN',0) for c in good)}
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'source_binding_sha256':record.sha(record.HERE/'source-binding.json'),
        'cases':cases,'counts':counts,'limits':p['limits'],'coordinates_mm':['1/10','1/5','1/2','1','5/2'],'cycle_unit':'cycle','lower_proof_payload_sha256':record.digest(raw),'lower_proof_payload_bytes':len(raw),'new_measurements':0,'operating_authority':'none'},raw

def main():
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['capture','replay']);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256');a=parser.parse_args()
    p=record.checked(a.freeze_sha256);target=record.HERE/'results/study.json';data=record.HERE/'results/lower-proofs.json.gz';state={}
    try:
        if a.mode=='replay':assert record.sha(target)==a.study_sha256
        result,raw=execute(a.freeze_sha256,p,state);record.checked(a.freeze_sha256)
        if a.mode=='capture':record.write_covers(data,raw);record.write(target,result)
        else:assert target.read_bytes()==record.encoded(result) and record.read_covers(data)[0]==raw,'exact logical primary replay'
        print({'status':'PASS','sha256':record.sha(target),'counts':result['counts']})
    except Exception as e:
        fail=record.HERE/('results/first-failure-primary-'+a.mode+'.json')
        if not fail.exists():record.write(fail,{'status':'FAIL','type':type(e).__name__,'reason':str(e),'progress':state})
        raise

if __name__=='__main__':main()
