"""Whole-report refusal controls and normalized evidence exchanges."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/crack-prefix-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'));import record;import audit
FREEZE='bee824bc63fdb1cde2c248485e058d28016092150ff8703f3924f6bae045b870'


def negative(check=False):
    original=record.load(STAGE/'results/study.json');audit.verify(original,FREEZE)
    mutations=[('missing-prefix',lambda d:d['features'].pop()),('missing-case',lambda d:d['cases'].pop()),
        ('future-life-feature',lambda d:d['features'][0]['payload'].update(Nf=4860)),
        ('future-mechanism-feature',lambda d:d['features'][0]['payload']['events'][0].update(first_crack='aS')),
        ('future-derived-cutoff',lambda d:d['features'][0]['payload']['events'][1].update(cycles_exact='4860')),
        ('linear-time',lambda d:d['cases'][0]['prediction']['reach_cycles'].__setitem__(0,'1')),
        ('log-time',lambda d:d['cases'][3]['prediction']['elapsed_cycles'].__setitem__(0,'1')),
        ('error-normalization',lambda d:next(c for c in d['cases'] if c['evaluation']['status']=='OBSERVED_REACH_SCORED')['evaluation'].update(elapsed_relative_absolute_error=['0','0'])),
        ('fracture-imputed',lambda d:next(c for c in d['cases'] if c['evaluation']['status']=='FRACTURE_BEFORE_REACH_UNSCORED')['evaluation'].update(status='OBSERVED_REACH_SCORED')),
        ('lost-outcome-imputed',lambda d:next(c for c in d['cases'] if c['evaluation']['status']=='MEASUREMENT_LOST_UNSCORED')['evaluation'].update(status='OBSERVED_REACH_SCORED')),
        ('false-row-success',lambda d:next(u for u in d['unit_summaries'] if u['all_scorable_elapsed_within_10_percent'] is False).update(all_scorable_elapsed_within_10_percent=True)),
        ('physical-promotion',lambda d:d.update(independent_source_transcription_review=True))]
    checks=[]
    for label,change in mutations:
        d=copy.deepcopy(original);change(d)
        try:audit.verify(d,FREEZE)
        except (AssertionError,ValueError,KeyError) as e:checks.append({'case':label,'rejected':True,'exception_type':type(e).__name__})
        else:raise AssertionError('forgery accepted:'+label)
    result={'status':'PASS','checks':checks,'complete_report_corruptions_refused':len(checks),'checker_sha256':record.sha(Path(__file__)),
        'study_sha256':record.sha(STAGE/'results/study.json'),'primary_model_or_study_imported':False}
    path=OUT/'crack-prefix-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE);receipt=OUT/'crack-prefix-fnd.json';created=record.load(receipt)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    parent=[record.load(OUT/('reported-crack-'+n+'.artifact.json'))['artifact_id'] for n in ['table','study']]
    prefix='successors/crack-prefix-v1/';paths=[('freeze',prefix+'freeze.json'),('source-binding',prefix+'source-binding.json'),
        ('study',prefix+'results/study.json'),('audit',prefix+'results/audit.json'),('analysis','docs/results/2026/11-19/crack-prefix-analysis.json')]
    units={'surface_coordinate':'mm','event_cycles':'cycle','elapsed_cycles':'cycle','relative_error':'1'};envelopes=[];checks=[]
    def errors(d):
        result=validate(d,'artifact',root=OWNER)+verify_payloads(d,root=OWNER)
        if d['units']!=units:result+=[{'code':'prefix_unit_contract','path':'units'}]
        return result
    for label,path in paths:
        d={'schema_version':'0.1.0','artifact_id':'AE-05:crack-prefix:1.0.0:'+label,'project_id':'AE-05','artifact_type':'ConditionalCrackReachTimingEvidence',
            'producer_version':'sha256:'+FREEZE,'payload_schema':'ae05/crack-prefix/'+label+'/1.0.0','payload_path':path,'payload_sha256':record.sha(OWNER/path),'units':units,'evidence_class':'derived',
            'provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':['urn:sha256:'+FREEZE,'urn:sha256:97744ac9ac3c49aee3f45b4b94bf7f82dbfdf7802fc3224b7e2b8652f55a2894'],'parent_artifact_ids':parent},
            'limitations':['Conditional descriptive reuse of one source-exposed,one-assessor transcription;no independent source review or physical chronology validation.',
                'Two reported surface-coordinate events only;no future mechanism,source fit,Nf or later reach enters predictions. Future metadata is evaluation-only.',
                'Arithmetic enclosures and authored10% diagnostics are not physical uncertainty,calibration,material-law identification or component/inspection life.',
                'Fracture-before-reach,lost outcomes and missing prefixes stay unscored;after-fracture extrapolation is counterfactual,not validated continuation.',
                'No new measurements,native predictor admission,hardware or operating authority. FND checks structure/payloads,not scientific applicability.']}
        assert not errors(d),errors(d);out=OUT/('crack-prefix-'+label+'.artifact.json')
        if check:assert out.read_bytes()==record.encoded(d)
        else:record.write(out,d)
        envelopes.append({'path':out.name,'sha256':record.sha(out)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(d)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['relative_error']='cycle'
            found=errors(fake);assert found;checks.append({'artifact':label,'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'envelopes':envelopes,'structured_tamper_refusals':len(checks),'checks':checks,
        'new_observation_dataset_claimed':False,'independent_source_review_claimed':False,'FND_source_changed':False}
    if check:assert receipt.read_bytes()==record.encoded(result)
    else:record.write(receipt,result)
    print({'status':'PASS','artifacts':len(envelopes),'structured_tamper_refusals':len(checks)})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['negative','contracts']);p.add_argument('--check',action='store_true');a=p.parse_args();globals()[a.mode](a.check)
