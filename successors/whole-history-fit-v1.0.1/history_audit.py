"""Separate source parsing,linear infeasibility duals and global fit readback."""
from collections import Counter
import csv
from fractions import Fraction as Q
from pathlib import Path
import sys
import history_records as record
import history_check_math as math

def independent_process():
    forbidden={record.HERE/'history_model.py',record.HERE/'history_shape.py',record.HERE/'study.py',record.PARENT/'numeric.py'}
    for module in list(sys.modules.values()):
        p=getattr(module,'__file__',None)
        if p and Path(p).resolve() in forbidden:raise AssertionError('new primary imported')

def input_boxes(ns,error):return [max(Q(0),n-error) for n in ns],[n+error for n in ns]

def parameter_domain(ns,error):
    lo,hi=input_boxes(ns,error);minimum=lo[4]-hi[0];maximum=hi[4]-lo[0];assert maximum>0
    if minimum<=0:return Q(0),Q(1)
    return max(Q(0),max(Q(0),lo[4]-hi[2])/maximum),min(Q(1),(hi[4]-lo[2])/minimum)

def dual_check(dual,fs,lo,hi,counts):
    def inequality(pair):
        i,j=pair;assert isinstance(i,int) and -1<=i<=4 and isinstance(j,int) and 0<=j<=4
        a=fs[j][0]-(Q(0) if i==-1 else fs[i][1]);b=hi[j]-(Q(0) if i==-1 else lo[i]);return a,b
    if dual['kind']=='ZERO_COEFFICIENT':
        a,b=inequality(dual['pair']);assert a==0 and b<0
    else:
        assert dual['kind']=='CROSSED_SPAN_BOUNDS'
        if dual['lower_pair'] is None:lower=Q(0)
        else:
            a,b=inequality(dual['lower_pair']);assert a<0;lower=b/a
        a,b=inequality(dual['upper_pair']);assert a>0;upper=b/a;assert lower>upper
    counts['linear_infeasibility_duals']+=1

def lower_check(obj,ns,error,counts):
    assert Q(obj['budget_cycles'])==error>0;lo,hi=input_boxes(ns,error)
    if obj['kind']=='SCALED_INCREMENT_EXCLUSION':
        increments=[(max(Q(0),lo[i+1]-hi[i]),hi[i+1]-lo[i]) for i in range(4)]
        left=(increments[0][0]*increments[3][0],increments[0][1]*increments[3][1]);right=(increments[1][0]*increments[2][0],increments[1][1]*increments[2][1])
        assert obj['increments']==[[str(a),str(b)] for a,b in increments] and list(map(Q,obj['left_product']))==list(left) and list(map(Q,obj['right_product']))==list(right)
        assert left[1]<right[0] or right[1]<left[0];counts['scaled_increment_exclusions']+=1;return
    assert obj['kind']=='PARAMETER_COVER';a,b=parameter_domain(ns,error);assert list(map(Q,obj['domain']))==[a,b]
    intervals=[]
    for leaf in obj['leaves']:
        l,r=Q(leaf['left']),Q(leaf['right']);assert a<=l<=r<=b
        if a<b:assert l<r
        fs=math.enclosed_shape(leaf['shape'],l,r);dual_check(leaf['dual'],fs,lo,hi,counts);intervals.append((l,r));counts['parameter_cover_leaves']+=1
    intervals.sort();assert intervals and intervals[0][0]==a and intervals[-1][1]==b and all(x[1]==y[0] for x,y in zip(intervals,intervals[1:]))
    if a==b:assert len(intervals)==1
    counts['complete_parameter_covers']+=1

def upper_check(obj,ns,upper,counts):
    u,offset,span=map(Q,[obj[k] for k in ['u','offset_cycles','span_cycles']]);assert 0<u<1 and offset>=0 and span>0
    fs=math.enclosed_shape(obj['shape'],u,u);pred=[(offset+span*a,offset+span*b) for a,b in fs]
    assert obj['predicted_cycles']==[[str(a),str(b)] for a,b in pred]
    error=max(abs(value-n) for n,box in zip(ns,pred,strict=True) for value in box)
    assert error==Q(obj['error_upper_cycles'])==upper;counts['finite_shape_upper_witnesses']+=1;counts['predicted_event_intervals']+=5

def verify(report,proofs,p,pin,counts):
    independent_process();fields=record.FIELDS
    with (record.INTAKE/'table-I.csv').open(newline='') as f:source=list(csv.DictReader(f))
    accepted=record.source_rows();assert len(source)==len(accepted)==len(report['cases'])==43
    assert report['status']=='PASS' and report['version']==record.VERSION and report['freeze_sha256']==pin and report['limits']==p['limits']
    assert report['source_binding_sha256']==record.sha(record.HERE/'source-binding.json') and report['new_measurements']==0 and report['operating_authority']=='none'
    assert report['coordinates_mm']==['1/10','1/5','1/2','1','5/2'] and report['cycle_unit']=='cycle'
    offset=0
    for i,(raw,parent,case) in enumerate(zip(source,accepted,report['cases'],strict=True)):
        rid='NASA-TN-D-8224:tableI:p'+raw['pdf_page']+':row'+raw['row_on_page'];assert rid==parent['record_id']==case['record_id']
        tokens=[raw[k] for k in fields];statuses=[{'b':'FAILED_BEFORE_REACH','d':'MEASUREMENT_LOST','---':'NOT_REPORTED'}.get(t,'REPORTED_VALUE') for t in tokens]
        assert case['source_cycle_tokens']==tokens and case['source_reach_statuses']==statuses
        assert case['source_life_status']==('REPORTED_LOWER_BOUND' if raw['Nf_cycles'].startswith('>') else 'REPORTED_VALUE')==parent['source_fields']['Nf_cycles']['status']
        eligible=all(t.isdigit() for t in tokens);assert case['eligible']==eligible;counts['source_rows_rejoined']+=1
        if not eligible:assert case['status']=='INCOMPLETE_REPORTED_HISTORY' and case['fit'] is None;continue
        ns=list(map(Q,tokens));assert 0<=ns[0]<ns[1]<ns[2]<ns[3]<ns[4]
        fit=case['fit'];lower,upper=map(Q,fit['minimum_error_interval_cycles']);assert 0<=lower<=upper
        upper_check(fit['witness'],ns,upper,counts)
        if lower>0:
            assert fit['lower_proof_index']==offset and proofs[offset]['case_index']==i;lower_check(proofs[offset]['proof'],ns,lower,counts);offset+=1
        else:assert fit['lower_proof_index'] is None
        gap=upper-lower;assert Q(fit['numerical_gap_cycles'])==gap and fit['positive_adjustment_lower_bound']==(lower>0)
        status='EXACT_REPORTED_COORDINATE_FIT' if upper==0 else 'GLOBAL_DISCREPANCY_ENCLOSED' if gap<=Q(p['error_gap_cycles']) else 'GLOBAL_DISCREPANCY_UNRESOLVED'
        assert case['status']==fit['status']==status and fit['iterations']<=p['fit_iteration_cap'];counts['complete_histories_checked']+=1
    assert offset==len(proofs)
    good=[c for c in report['cases'] if c['eligible']]
    summary={'source_rows':43,'complete_histories':len(good),'incomplete_histories':43-len(good),'statuses':dict(Counter(c['status'] for c in report['cases'])),
        'positive_adjustment_lower_bounds':sum(c['fit']['positive_adjustment_lower_bound'] for c in good),'lower_proof_kinds':dict(Counter(x['proof']['kind'] for x in proofs)),
        'oracle_unknown_calls':sum(c['fit']['oracle_calls'].get('UNKNOWN',0) for c in good)}
    assert report['counts']==summary and record.digest(record.encoded(proofs))==report['lower_proof_payload_sha256'] and len(record.encoded(proofs))==report['lower_proof_payload_bytes'];independent_process();return summary
