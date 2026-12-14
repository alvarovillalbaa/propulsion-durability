"""Independent CSV prefixes, Decimal120 timing and complete exact score rebuild."""
import argparse
from collections import Counter
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
import hashlib
import record

ARMS=['constant_surface_rate','constant_log_surface_rate'];TARGETS=['1/2','1','5/2']


def decimal(q):
    q=F(q);return D(q.numerator)/D(q.denominator)


def summarize(cases):
    usable=[c['evaluation'] for c in cases if c['evaluation']['status']=='OBSERVED_REACH_SCORED']
    def average(key):
        if not usable:return None
        return [str(sum((F(v[key][i]) for v in usable),F(0))/len(usable)) for i in range(2)]
    return {'scheduled':len(cases),'status_counts':dict(Counter(c['evaluation']['status'] for c in cases)),
        'elapsed_diagnostics':dict(Counter(v['elapsed_diagnostic'] for v in usable)),
        'total_diagnostics':dict(Counter(v['total_diagnostic'] for v in usable)),
        'total_within_but_elapsed_outside':sum(v['total_diagnostic']=='WITHIN_10_PERCENT' and v['elapsed_diagnostic']=='OUTSIDE_10_PERCENT' for v in usable),
        'mean_elapsed_relative_absolute_error':average('elapsed_relative_absolute_error'),'mean_total_relative_absolute_error':average('total_relative_absolute_error'),
        'fracture_orders':dict(Counter(c['evaluation']['fracture_order'] for c in cases if c['evaluation']['status']=='FRACTURE_BEFORE_REACH_UNSCORED'))}


def score(prediction,token,nf):
    result={'status':'MISSING_PREFIX','observed_elapsed_cycles_exact':None,'error_cycles':None,'elapsed_relative_absolute_error':None,
        'total_relative_absolute_error':None,'elapsed_diagnostic':'NOT_SCORED','total_diagnostic':'NOT_SCORED','fracture_order':'NOT_APPLICABLE'}
    if prediction is None:return result
    if token in ['b','d','---']:
        result['status']={'b':'FRACTURE_BEFORE_REACH_UNSCORED','d':'MEASUREMENT_LOST_UNSCORED','---':'NOT_REPORTED_UNSCORED'}[token]
        if token=='b':
            assert nf.isdigit();failure=F(nf);l,h=map(F,prediction['reach_cycles'])
            result['fracture_order']='BEFORE_REPORTED_FRACTURE_CONFLICT' if h<failure else 'AFTER_REPORTED_FRACTURE_UNSCORED' if l>failure else 'SAME_PRINTED_CYCLE_UNRESOLVED' if l==h==failure else 'NUMERIC_ORDER_UNRESOLVED'
        return result
    assert token.isdigit();actual=int(token);cut=int(prediction['cutoff_cycles_exact']);remaining=actual-cut;assert remaining>0
    l,h=[F(t)-actual for t in prediction['reach_cycles']]
    ab=[min(abs(l),abs(h)) if l*h>0 else F(0),max(abs(l),abs(h))]
    rel=[v/remaining for v in ab];total=[v/actual for v in ab]
    def label(x):return 'WITHIN_10_PERCENT' if 10*x[1]<=1 else 'OUTSIDE_10_PERCENT' if 10*x[0]>1 else 'UNRESOLVED'
    result.update(status='OBSERVED_REACH_SCORED',observed_elapsed_cycles_exact=str(remaining),error_cycles=list(map(str,[l,h])),
        elapsed_relative_absolute_error=list(map(str,rel)),total_relative_absolute_error=list(map(str,total)),elapsed_diagnostic=label(rel),total_diagnostic=label(total))
    return result


def verify(study,pin):
    record.checked(pin)
    assert study['version']==record.VERSION and study['status']=='PASS' and study['freeze_sha256']==pin
    assert study['source_intake_sha256']==record.sha(record.PARENT/'results/study.json')
    raw=(record.PARENT/'table-I.csv').read_text().splitlines();heads=raw[0].split(',');source=[dict(zip(heads,l.split(','),strict=True)) for l in raw[1:]]
    assert len(source)==len(study['features'])==43 and len(study['cases'])==258
    parent=record.parent_rows();expected_cases=[];expected_features=[];linear=logarithmic=0
    for idx,(fields,feature,row) in enumerate(zip(source,study['features'],parent,strict=True)):
        rid='NASA-TN-D-8224:tableI:p'+fields['pdf_page']+':row'+fields['row_on_page'];assert rid==row['record_id']
        p1,p2=fields['N_at_0.1mm'],fields['N_at_0.2mm'];valid=p1.isdigit() and p2.isdigit()
        if not valid:assert p1==p2=='---';payload=None;digest=None
        else:
            n1,n2=int(p1),int(p2);assert 0<=n1<n2
            payload={'schema':'crack-prefix/1','units':{'surface_coordinate':'mm','cycles':'cycle'},'events':[
                {'surface_c_mm_exact':'1/10','cycles_exact':p1},{'surface_c_mm_exact':'1/5','cycles_exact':p2}]}
            digest=hashlib.sha256(record.encoded(payload)).hexdigest()
        expected_feature={'record_id':rid,'prefix_status':'TWO_REPORTED_EVENTS' if valid else 'MISSING_PREFIX','payload':payload,'payload_sha256':digest}
        assert feature==expected_feature;expected_features.append(expected_feature)
        for arm_index,arm in enumerate(ARMS):
            for target_index,target in enumerate(TARGETS):
                observed=study['cases'][idx*6+arm_index*3+target_index];prediction=observed['prediction']
                if not valid:assert prediction is None
                else:
                    assert set(prediction)=={'cutoff_cycles_exact','elapsed_cycles','reach_cycles'} and prediction['cutoff_cycles_exact']==p2
                    elapsed=list(map(F,prediction['elapsed_cycles']));reach=list(map(F,prediction['reach_cycles']))
                    assert elapsed[0]<=elapsed[1] and elapsed[1]-elapsed[0]<=F(1,10**20)
                    assert reach==[n2+v for v in elapsed]
                    if arm_index==0:
                        exact=(F(target)*10-2)*(n2-n1);assert elapsed==[exact,exact];linear+=1
                    else:
                        with localcontext() as ctx:
                            ctx.prec=120;expected=(decimal(target)*5).ln()/D(2).ln()*D(n2-n1)
                            assert decimal(elapsed[0])<=expected<=decimal(elapsed[1]);logarithmic+=1
                key=['N_at_0.5mm','N_at_1.0mm','N_at_2.5mm'][target_index];token=fields[key]
                outcome_status={'b':'FAILED_BEFORE_REACH','d':'MEASUREMENT_LOST','---':'NOT_REPORTED'}.get(token,'REPORTED_VALUE')
                expected={'record_id':rid,'arm':arm,'target_surface_c_mm_exact':target,'prefix_sha256':digest,'prediction':prediction,
                    'source_outcome_status':outcome_status,'posthoc_source_mechanism':row['posthoc_source_mechanism'],'evaluation':score(prediction,token,fields['Nf_cycles'])}
                assert observed==expected;expected_cases.append(expected)
    summaries={arm:summarize([c for c in expected_cases if c['arm']==arm]) for arm in ARMS};assert study['summaries']==summaries
    units=[]
    for f in expected_features:
        for arm in ARMS:
            eligible=[c for c in expected_cases if c['record_id']==f['record_id'] and c['arm']==arm and c['evaluation']['status']=='OBSERVED_REACH_SCORED']
            units.append({'record_id':f['record_id'],'arm':arm,'scorable_target_count':len(eligible),
                'maximum_elapsed_relative_absolute_error':None if not eligible else [str(max(F(c['evaluation']['elapsed_relative_absolute_error'][i]) for c in eligible)) for i in [0,1]],
                'all_scorable_elapsed_within_10_percent':None if not eligible else all(c['evaluation']['elapsed_diagnostic']=='WITHIN_10_PERCENT' for c in eligible)})
    assert study['unit_summaries']==units
    strata=[]
    for arm in ARMS:
        for mechanism in ['CORNER_NO_A_FLAG','CORNER_WITH_A_FLAG','SURFACE_FIRST','NOT_REPORTED']:
            strata.append({'arm':arm,'posthoc_source_mechanism':mechanism,**summarize([c for c in expected_cases if c['arm']==arm and c['posthoc_source_mechanism']==mechanism])})
    assert study['posthoc_strata']==strata
    inventory=[{'record_id':r['record_id'],'mutation':m,'identical_prefix_and_predictions':True} for r in parent for m in
        ['life','future_reaches','mechanism','loading_context','source_fit','identity','future_status','future_label']]
    control=study['future_isolation'];assert control['checks']==inventory and control['mutations_checked']==344 and control['prediction_slots_compared']==2064
    assert control['non_null_prediction_comparisons']==2016 and control['abstention_comparisons']==48
    assert control['physical_acquisition_chronology_authenticated'] is False
    counts={'source_rows':43,'anonymous_prefixes':42,'scheduled_predictions':258,
        'status_counts':dict(Counter(c['evaluation']['status'] for c in expected_cases)),'unit_summary_slots':86,'posthoc_strata':8}
    assert study['counts']==counts
    assert all(study[k] is False for k in ['untouched_holdout','independent_source_transcription_review','physical_acquisition_chronology_authenticated',
        'native_predictor_training_or_scoring','material_growth_law_identified','component_life_or_inspection_limit','physical_uncertainty_bounds'])
    assert study['new_measurements']==0 and study['operating_authority']=='none'
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'study_sha256':record.sha(record.HERE/'results/study.json'),'counts':counts,
        'independent_linear_predictions':linear,'Decimal120_logarithmic_predictions':logarithmic,
        'exact_observed_scores':sum(c['evaluation']['status']=='OBSERVED_REACH_SCORED' for c in expected_cases),
        'primary_model_or_study_imported':False,'causality_mutation_inventory_checked':344,
        'causality_mutation_execution_is_primary_runtime_evidence':True,'independent_physical_source_validation':False,
        'scope':'Separate CSV feature reconstruction and arithmetic;input whitelist verified;primary future-mutation execution inventory checked,not an independent physical chronology or human transcription assessment.'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True)
    p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args()
    src=record.HERE/'results/study.json';assert record.sha(src)==a.study_sha256
    obj=verify(record.load(src),a.freeze_sha256);path=record.HERE/'results/audit.json'
    if a.mode=='capture':record.write(path,obj)
    elif record.sha(path)!=a.audit_sha256 or path.read_bytes()!=record.encoded(obj):raise ValueError('exact audit replay')
    print({'status':'PASS','mode':a.mode,'sha256':record.sha(path),'counts':obj['counts']})
