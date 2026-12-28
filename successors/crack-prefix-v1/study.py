"""Complete source-conditional target comparison with future-data isolation."""
import argparse
from collections import Counter
import copy
from fractions import Fraction as Q
import hashlib
import model
import record


def summary(cases):
    scored=[c for c in cases if c['evaluation']['status']=='OBSERVED_REACH_SCORED']
    def mean(field):
        return None if not scored else [str(sum((Q(c['evaluation'][field][i]) for c in scored),Q(0))/len(scored)) for i in range(2)]
    return {'scheduled':len(cases),'status_counts':dict(Counter(c['evaluation']['status'] for c in cases)),
        'elapsed_diagnostics':dict(Counter(c['evaluation']['elapsed_diagnostic'] for c in scored)),
        'total_diagnostics':dict(Counter(c['evaluation']['total_diagnostic'] for c in scored)),
        'total_within_but_elapsed_outside':sum(c['evaluation']['total_diagnostic']=='WITHIN_10_PERCENT' and c['evaluation']['elapsed_diagnostic']=='OUTSIDE_10_PERCENT' for c in scored),
        'mean_elapsed_relative_absolute_error':mean('elapsed_relative_absolute_error'),'mean_total_relative_absolute_error':mean('total_relative_absolute_error'),
        'fracture_orders':dict(Counter(c['evaluation']['fracture_order'] for c in cases if c['evaluation']['status']=='FRACTURE_BEFORE_REACH_UNSCORED'))}


def future_controls(rows):
    checks=[]
    for row in rows:
        original=model.make_prefix(row)
        def signature(prefix):return record.encoded([None if prefix is None else model.predict(prefix,arm,target) for arm in model.ARMS for target in model.TARGETS])
        signature_before=signature(original)
        for name in ['life','future_reaches','mechanism','loading_context','source_fit','identity','future_status','future_label']:
            d=copy.deepcopy(row)
            if name=='life':d['source_fields']['Nf_cycles'].update(status='REPORTED_VALUE',value_exact='1')
            elif name=='future_reaches':
                for k in ['N_at_0.5mm','N_at_1.0mm','N_at_2.5mm']:d['source_fields'][k].update(status='REPORTED_VALUE',value_exact='1')
            elif name=='mechanism':d.update(first_crack_token='aS',posthoc_source_mechanism='future-label',surface_interaction_a=True)
            elif name=='loading_context':d.update(R_exact='999',Smax_MPa_exact='0')
            elif name=='source_fit':
                for k in ['B_per_cycle','linear_extent_mm','penetration_c_mm']:d['source_fields'][k].update(value_exact='999999999')
            elif name=='identity':d.update(record_id='future-biased-identity',pdf_page=999,row_on_page=999)
            elif name=='future_status':
                for k in ['N_at_0.5mm','N_at_1.0mm','N_at_2.5mm']:d['source_fields'][k].update(status='FAILED_BEFORE_REACH',value_exact=None)
            else:d['future_remaining_life']=0
            after=model.make_prefix(d);assert after==original and signature(after)==signature_before
            checks.append({'record_id':row['record_id'],'mutation':name,'identical_prefix_and_predictions':True})
    return {'mutations_checked':len(checks),'prediction_slots_compared':len(checks)*6,
        'non_null_prediction_comparisons':sum(model.make_prefix(r) is not None for r in rows)*48,
        'abstention_comparisons':sum(model.make_prefix(r) is None for r in rows)*48,'checks':checks,
        'physical_acquisition_chronology_authenticated':False,'scope':'Software input isolation only;future evaluation metadata may change scores but cannot change any prediction.'}


def build(pin):
    record.checked(pin);rows=record.parent_rows();features=[];cases=[]
    for row in rows:
        prefix=model.make_prefix(row);digest=None if prefix is None else hashlib.sha256(record.encoded(prefix)).hexdigest()
        features.append({'record_id':row['record_id'],'prefix_status':'MISSING_PREFIX' if prefix is None else 'TWO_REPORTED_EVENTS','payload':prefix,'payload_sha256':digest})
        for arm in model.ARMS:
            for target,key in zip(model.TARGETS,['N_at_0.5mm','N_at_1.0mm','N_at_2.5mm'],strict=True):
                prediction=None if prefix is None else model.predict(prefix,arm,target)
                outcome=row['source_fields'][key]
                cases.append({'record_id':row['record_id'],'arm':arm,'target_surface_c_mm_exact':target,'prefix_sha256':digest,
                    'prediction':prediction,'source_outcome_status':outcome['status'],'posthoc_source_mechanism':row['posthoc_source_mechanism'],
                    'evaluation':model.evaluate(prediction,outcome,row['source_fields']['Nf_cycles'])})
    summaries={arm:summary([c for c in cases if c['arm']==arm]) for arm in model.ARMS}
    units=[]
    for feature in features:
        for arm in model.ARMS:
            selected=[c for c in cases if c['arm']==arm and c['record_id']==feature['record_id'] and c['evaluation']['status']=='OBSERVED_REACH_SCORED']
            units.append({'record_id':feature['record_id'],'arm':arm,'scorable_target_count':len(selected),
                'maximum_elapsed_relative_absolute_error':None if not selected else [str(max(Q(c['evaluation']['elapsed_relative_absolute_error'][i]) for c in selected)) for i in range(2)],
                'all_scorable_elapsed_within_10_percent':None if not selected else all(c['evaluation']['elapsed_diagnostic']=='WITHIN_10_PERCENT' for c in selected)})
    strata=[]
    for arm in model.ARMS:
        for mechanism in ['CORNER_NO_A_FLAG','CORNER_WITH_A_FLAG','SURFACE_FIRST','NOT_REPORTED']:
            strata.append({'arm':arm,'posthoc_source_mechanism':mechanism,**summary([c for c in cases if c['arm']==arm and c['posthoc_source_mechanism']==mechanism])})
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'source_intake_sha256':record.sha(record.PARENT/'results/study.json'),
        'features':features,'cases':cases,'summaries':summaries,'unit_summaries':units,'posthoc_strata':strata,'future_isolation':future_controls(rows),
        'counts':{'source_rows':len(rows),'anonymous_prefixes':sum(f['payload'] is not None for f in features),'scheduled_predictions':len(cases),
            'status_counts':dict(Counter(c['evaluation']['status'] for c in cases)),'unit_summary_slots':len(units),'posthoc_strata':len(strata)},
        'new_measurements':0,'untouched_holdout':False,'independent_source_transcription_review':False,'physical_acquisition_chronology_authenticated':False,
        'native_predictor_training_or_scoring':False,'material_growth_law_identified':False,'component_life_or_inspection_limit':False,'physical_uncertainty_bounds':False,
        'operating_authority':'none'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True);p.add_argument('--study-sha256');a=p.parse_args()
    obj=build(a.freeze_sha256);path=record.HERE/'results/study.json'
    if a.mode=='capture':record.write(path,obj)
    elif record.sha(path)!=a.study_sha256 or path.read_bytes()!=record.encoded(obj):raise ValueError('exact study replay')
    print({'status':'PASS','mode':a.mode,'sha256':record.sha(path),'counts':obj['counts']})
