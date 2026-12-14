"""Complete result refusal controls and source-bound FND exchanges."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/reported-crack-growth-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import record
import audit
FREEZE='3952a784e3a7931477f52c422f09d44c5837ed1462a6bdecee4fcef61826b330'


def negative(check=False):
    original=record.load(STAGE/'results/study.json');audit.verify(original,FREEZE)
    mutations=[('missing-row',lambda d:d['rows'].pop()),('missing-threshold',lambda d:d['thresholds'].pop()),
        ('missing-interval',lambda d:d['intervals'].pop()),('censored-life-promoted',lambda d:d['rows'][9]['source_fields']['Nf_cycles'].update(status='REPORTED_VALUE')),
        ('fracture-as-reach',lambda d:next(t for t in d['thresholds'] if t['status']=='FAILED_BEFORE_REACH').update(status='REPORTED_VALUE',cycles_exact='4860')),
        ('loss-as-fracture',lambda d:next(t for t in d['thresholds'] if t['status']=='MEASUREMENT_LOST').update(status='FAILED_BEFORE_REACH')),
        ('surface-as-corner',lambda d:d['rows'][0].update(posthoc_source_mechanism='CORNER_NO_A_FLAG')),
        ('interaction-erased',lambda d:d['rows'][1].update(surface_interaction_a=False)),
        ('changed-reach',lambda d:d['rows'][0]['source_fields']['N_at_0.1mm'].update(value_exact='4800')),
        ('wrong-secant',lambda d:d['intervals'][0].update(surface_secant_mm_per_cycle_exact='1')),
        ('wrong-life-fraction',lambda d:d['corner_fractions'][0].update(fraction_exact='1')),
        ('predictor-promotion',lambda d:d.update(native_predictor_training_or_scoring=True))]
    checks=[]
    for label,mutate in mutations:
        d=copy.deepcopy(original);mutate(d)
        try:audit.verify(d,FREEZE)
        except (AssertionError,ValueError,KeyError) as e:checks.append({'case':label,'rejected':True,'exception_type':type(e).__name__})
        else:raise AssertionError('forgery accepted:'+label)
    result={'status':'PASS','complete_report_corruptions_refused':len(checks),'checks':checks,'checker_sha256':record.sha(Path(__file__)),
        'study_sha256':record.sha(STAGE/'results/study.json'),'primary_model_or_study_imported':False}
    path=OUT/'reported-crack-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE);s=record.load(STAGE/'results/study.json');receipt=OUT/'reported-crack-fnd.json'
    created=record.load(receipt)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    prefix='successors/reported-crack-growth-v1/'
    paths=[('source',prefix+'source/NASA-TN-D-8224.pdf','literature'),('table',prefix+'table-I.csv','literature'),
        ('secondary-cycle-entry',prefix+'source/cycle-check.tsv','literature'),('acquisition',prefix+'source/acquisition.json','derived'),
        ('source-binding',prefix+'source-binding.json','derived'),('freeze',prefix+'freeze.json','derived'),
        ('study',prefix+'results/study.json','derived'),('audit',prefix+'results/audit.json','derived'),('analysis','docs/results/2026/11-19/reported-crack-analysis.json','derived')]
    units={'surface_coordinate':'mm','maximum_net_section_stress':'MPa','load_ratio':'1','cycles':'cycle','life_fraction':'1','surface_secant':'mm/cycle','source_B':'1/cycle'}
    limits=['One source-exposed NASA table;normalized manual transcription and secondary cycle entry share one visual assessor. No independent physical source validation.',
        'Retain43reported rows,not authenticated physical serial IDs. One life lower bound and distinct fracture/lost/unreported statuses stay explicit.',
        'Retrospective life fractions and surface-coordinate secants are not early prognostic features,Paris coefficients or qualified material/inspection life.',
        'No2024-T3to6061/blade transfer,native predictor admission,physical uncertainty,new measurements or operating authority. Redistribution rights unresolved.']
    artifacts=[];checks=[];table_artifact=None
    def errors(obj,kind):
        found=validate(obj,kind,root=OWNER)+verify_payloads(obj,root=OWNER)
        if kind=='artifact' and obj['units']!=units:found+=[{'code':'source_unit_contract','path':'units'}]
        return found
    for label,path,evidence in paths:
        d={'schema_version':'0.1.0','artifact_id':'AE-05:reported-crack-growth:1.0.0:'+label,'project_id':'AE-05','artifact_type':'ReportedCrackCoordinateEvidence',
            'producer_version':'sha256:'+FREEZE,'payload_schema':'ae05/reported-crack-growth/'+label+'/1.0.0','payload_path':path,'payload_sha256':record.sha(OWNER/path),
            'units':units,'evidence_class':evidence,'provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,
                'source_refs':['https://ntrs.nasa.gov/api/citations/19760023517/downloads/19760023517.pdf','urn:sha256:853f74c49f638639acf663774e0cb933308c535d4a153e3e27538895edbd75ee'],'parent_artifact_ids':[]},'limitations':limits}
        assert not errors(d,'artifact'),errors(d,'artifact');out=OUT/('reported-crack-'+label+'.artifact.json')
        if check:assert out.read_bytes()==record.encoded(d)
        else:record.write(out,d)
        artifacts.append({'path':out.name,'sha256':record.sha(out)})
        if label=='table':table_artifact=d
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(d)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['surface_secant']='mm'
            found=errors(fake,'artifact');assert found
            checks.append({'id':label,'kind':'artifact','tamper':kind,'rejected':True,'structured_errors':found})
    d={'schema_version':'0.1.0','dataset_id':'AE-05:reported-crack-growth:1.0.0:tableI','project_id':'AE-05',
        'payload':{'artifact_id':table_artifact['artifact_id'],'sha256':table_artifact['payload_sha256'],'hash_scope':'payload','locator':table_artifact['payload_path']},
        'source_url':'https://ntrs.nasa.gov/api/citations/19760023517/downloads/19760023517.pdf','source_version':'NASA-TN-D-8224;sha256:853f74c49f638639acf663774e0cb933308c535d4a153e3e27538895edbd75ee',
        'accessed_on':'2026-11-19','evidence_class':'literature','rights':{'status':'unresolved','basis':'Public NASA access and distribution statement observed;redistribution licensing not independently resolved.','allowed_uses':[],'redistribution':'requires_review'},
        'sensitivity':'public_nonpersonal','row_count':43,'splits':[{'name':'source_exposed_descriptive','record_ids':[r['record_id'] for r in s['rows']]}],
        'split_policy':{'grouping_key':'source_table_row_locator;not_authenticated_specimen','time_policy':'Threshold cycles are within-row reported events,not row order or authenticated acquisition chronology.',
            'deduplication_policy':'All43rows retained including life lower bound;secondary transcription is another view of the same source,not new specimens.',
            'holdout_access_policy':'All source rows exposed;no untouched holdout or causal predictor admission.'},'parent_dataset_ids':[],'limitations':limits}
    assert not errors(d,'dataset'),errors(d,'dataset');path=OUT/'reported-crack-table.dataset.json'
    if check:assert path.read_bytes()==record.encoded(d)
    else:record.write(path,d)
    dataset={'path':path.name,'sha256':record.sha(path)}
    for kind in ['hash','row-count','duplicate-locator']:
        fake=copy.deepcopy(d)
        if kind=='hash':fake['payload']['sha256']='0'*64
        elif kind=='row-count':fake['row_count']=42
        else:fake['splits'][0]['record_ids'][1]=fake['splits'][0]['record_ids'][0]
        found=errors(fake,'dataset');assert found
        checks.append({'id':'tableI','kind':'dataset','tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'datasets':[dataset],'source_row_locators':43,
        'structured_tamper_refusals':len(checks),'checks':checks,'new_observation_dataset_claimed':False,'physical_specimen_IDs_authenticated':False,'FND_source_changed':False}
    if check:assert receipt.read_bytes()==record.encoded(result)
    else:record.write(receipt,result)
    print({'status':'PASS','artifacts':len(artifacts),'datasets':1,'structured_tamper_refusals':len(checks)})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['negative','contracts']);p.add_argument('--check',action='store_true');a=p.parse_args();globals()[a.mode](a.check)
