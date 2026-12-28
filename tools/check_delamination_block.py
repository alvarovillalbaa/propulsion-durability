"""Whole-report/tape corruptions and licensed source/derived FND-01 identity."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/delamination-block-v1'
OUT = OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE))
sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import block_records as record
import block_audit as domain
FREEZE = '5a068f73ddad0e6b8e0867c641fbb56f66df5e7a023e18021906c477c09cf121'
UNITS = {'cycles':'cycle','coordinate':'mm','growth_rate':'mm/cycle','normalized_G':'1','source_VA_CA_rate_ratio':'1','squared_error':'mm2'}


def negative(check=False):
    protocol = record.checked(FREEZE)
    original = record.load(STAGE/'results/study.json')
    _,tapes = record.uncompressed(STAGE/'results/tape.json.gz')
    audit = record.load(STAGE/'results/audit.json')
    assert audit['status']=='PASS' and audit['study_sha256']==record.sha(STAGE/'results/study.json')
    assert domain.verify(original,tapes,protocol,FREEZE)==audit['counts']
    def future_right(d,t):
        row = next(v for v in t[0]['rows'] if v[5] is not None)
        row[1] += 1
    def slope(d,t):
        row = next(v for v in t[0]['rows'] if v[5] is not None and v[5]!='0')
        row[5] = '0'
    def hidden_future(d,t):
        row = next(v for v in t[0]['rows'] if v[3]>v[1])
        row[3] = row[1]
    def wrong_target(d,t):
        row = next(v for v in t[0]['rows'] if v[4]>=0)
        row[4] -= 1
    def score(d,t):
        value = next(v for v in d['records'][0]['total']['scores'] if v['arm']=='causal' and v['stratum']=='all')
        value['mean_absolute_error_mm'] = ['0','0']
    mutations = [
        ('missing-record',lambda d,t:d['records'].pop()),
        ('missing-row-proof',lambda d,t:t[0]['rows'].pop()),
        ('causal-support-uses-future',future_right),('causal-slope-forged',slope),
        ('centred-lookahead-hidden',hidden_future),('target-before-horizon',wrong_target),
        ('physical-material-promotion',lambda d,t:d.update(physical_material_law_identified=True)),
        ('favourable-score-invented',score),
        ('negative-rates-erased',lambda d,t:d['records'][1]['total']['counts'].update(causal_negative_rate=0)),
        ('source-hash-forged',lambda d,t:d['records'][0].update(raw_sha256='0'*64)),
        ('wrong-rate-unit',lambda d,t:d['units'].update(growth_rate='mm')),
        ('observer-source-feature-hash',lambda d,t:d['records'][0].update(causal_observation_sha256='0'*64))]
    checks = []
    for name,mutate in mutations:
        fake,altered = copy.deepcopy(original),copy.deepcopy(tapes)
        mutate(fake,altered)
        assert fake!=original or altered!=tapes
        raw = record.encoded(altered)
        fake['tape_sha256'],fake['tape_bytes'] = record.digest(raw),len(raw)
        try:
            domain.verify(fake,altered,protocol,FREEZE)
        except (AssertionError,ValueError,KeyError,TypeError) as error:
            checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'delamination_domain_rejection','type':type(error).__name__}]})
        else:
            raise AssertionError('corruption admitted:'+name)
    result = {'status':'PASS','positive_baseline_verified':True,'complete_report_corruptions_refused':len(checks),
        'checks':checks,'checker_sha256':record.sha(Path(__file__)),
        'study_sha256':record.sha(STAGE/'results/study.json'),'audit_sha256':record.sha(STAGE/'results/audit.json'),
        'tampered_tape_identity_recomputed_before_domain_check':True}
    path = OUT/'delamination-block-negative.json'
    if check:
        assert path.read_bytes()==record.encoded(result)
    else:
        record.write(path,result)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE)
    target = OUT/'delamination-block-fnd.json'
    created = record.load(target)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    protocol = record.load(STAGE/'protocol.json')
    intake,files = record.manifests()
    specs = [('source-t11',STAGE/'source'/files[0]['local'],'literature'),('source-t12',STAGE/'source'/files[1]['local'],'literature'),
        ('acquisition',STAGE/'source/acquisition.json','derived'),('freeze',STAGE/'freeze.json','derived'),
        ('study',STAGE/'results/study.json','derived'),('tape',STAGE/'results/tape.json.gz','derived'),
        ('audit',STAGE/'results/audit.json','derived'),('analysis',OUT/'delamination-block-analysis.json','derived'),
        ('points',OUT/'delamination-block-points.csv.gz','derived')]
    limits = protocol['limits']+[
        'Source attribution:Jensen,Carreras,Bak,Lindgaard(2023),Mendeley Data v1,10.17632/gj69dy4pcp.1,CCBY4.0(https://creativecommons.org/licenses/by/4.0/). Raw files unchanged;our operators/scores are derived modifications without endorsement.',
        'Both numeric-file envelopes refer to two repetitions in ONE published dataset,not independent datasets or authenticated physical serials. No raw-image audit or full-folder completeness.']
    artifacts,datasets,checks,source_artifacts = [],[],[],{}
    def errors(obj,kind):
        found = validate(obj,kind,root=OWNER)+verify_payloads(obj,root=OWNER)
        if kind=='artifact' and obj['units']!=UNITS:
            found += [{'code':'delamination_units','path':'units'}]
        return found
    for name,payload,evidence in specs:
        obj = {'schema_version':'0.1.0','artifact_id':'AE-05:delamination-block:1.0.0:'+name,'project_id':'AE-05',
            'artifact_type':'SourceBoundDelaminationRateEvidence','producer_version':'sha256:'+FREEZE,
            'payload_schema':'ae05/delamination-block/'+name+'/1.0.0','payload_path':str(payload.relative_to(OWNER)),
            'payload_sha256':record.sha(payload),'units':UNITS,'evidence_class':evidence,
            'provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,
                'source_refs':['https://doi.org/10.17632/gj69dy4pcp.1','urn:sha256:'+record.sha(STAGE/'source/acquisition.json')],
                'parent_artifact_ids':[]},'limitations':limits}
        assert not errors(obj,'artifact'),errors(obj,'artifact')
        path = OUT/('delamination-block-'+name+'.artifact.json')
        if check:
            assert path.read_bytes()==record.encoded(obj)
        else:
            record.write(path,obj)
        artifacts.append({'path':path.name,'sha256':record.sha(path)})
        if name.startswith('source-'):
            source_artifacts[name] = obj
        for kind in ['hash','producer','units']:
            fake = copy.deepcopy(obj)
            if kind=='hash':
                fake['payload_sha256']='0'*64
            elif kind=='producer':
                fake['producer_version']='main'
            else:
                fake['units']['growth_rate']='mm'
            found = errors(fake,'artifact')
            assert found
            checks.append({'artifact':name,'kind':'artifact','tamper':kind,'rejected':True,'structured_errors':found})
    for name,source in zip(['source-t11','source-t12'],intake['numeric_histories'],strict=True):
        artifact = source_artifacts[name]
        identifiers = [source['file']+':data-row:'+str(i) for i in range(source['rows'])]
        obj = {'schema_version':'0.1.0','dataset_id':'AE-05:delamination-block:1.0.0:'+name,'project_id':'AE-05',
            'payload':{'artifact_id':artifact['artifact_id'],'sha256':artifact['payload_sha256'],'hash_scope':'payload','locator':artifact['payload_path']},
            'source_url':'https://data.mendeley.com/datasets/gj69dy4pcp/1','source_version':'10.17632/gj69dy4pcp.1;sha256:'+artifact['payload_sha256'],
            'accessed_on':'2026-11-20','evidence_class':'literature',
            'rights':{'status':'permission_confirmed','basis':'Official version1snapshot declares CC BY4.0;attribution/license link and derived changes retained. Third-party rights are not independently audited.',
                'allowed_uses':['private_research','derived_analysis_with_attribution'],'redistribution':'allowed'},
            'sensitivity':'public_nonpersonal','row_count':source['rows'],
            'splits':[{'name':'source_exposed_descriptive','record_ids':identifiers}],
            'split_policy':{'grouping_key':'publisher_numeric_file_locator;not_authenticated_physical_serial',
                'time_policy':'Increasing reported N within each file;current-prefix filtering excludes future rows and derivative/ratio columns. No authenticated real-time latency or physical event time.',
                'deduplication_policy':'All file rows retained including signed/nonmonotone coordinates. Repetitions/windows/blocks do not create independent specimens.',
                'holdout_access_policy':'All rows exposed before freeze;no training search,untouched holdout or prospective validation.'},
            'parent_dataset_ids':[],'limitations':limits}
        assert not errors(obj,'dataset'),errors(obj,'dataset')
        path = OUT/('delamination-block-'+name+'.dataset.json')
        if check:
            assert path.read_bytes()==record.encoded(obj)
        else:
            record.write(path,obj)
        datasets.append({'path':path.name,'sha256':record.sha(path)})
        for kind in ['hash','row-count','duplicate-locator']:
            fake = copy.deepcopy(obj)
            if kind=='hash':
                fake['payload']['sha256']='0'*64
            elif kind=='row-count':
                fake['row_count']-=1
            else:
                fake['splits'][0]['record_ids'][1]=fake['splits'][0]['record_ids'][0]
            found = errors(fake,'dataset')
            assert found
            checks.append({'artifact':name,'kind':'dataset','tamper':kind,'rejected':True,'structured_errors':found})
    result = {'status':'PASS','created_at':created,'artifacts':artifacts,'datasets':datasets,
        'structured_tamper_refusals':len(checks),'checks':checks,'one_published_dataset_DOI':'10.17632/gj69dy4pcp.1',
        'external_published_numeric_files_added':2,'source_row_locators':16777,'new_physical_measurements':0,
        'physical_serials_authenticated':False,'FND_source_changed':False}
    if check:
        assert target.read_bytes()==record.encoded(result)
    else:
        record.write(target,result)
    print({'status':'PASS','artifacts':len(artifacts),'dataset_file_envelopes':len(datasets),'structured_tamper_refusals':len(checks)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=['negative','contracts'])
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    globals()[args.mode](args.check)
