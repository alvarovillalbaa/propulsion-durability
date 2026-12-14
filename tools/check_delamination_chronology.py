"""Actual whole-record corruptions and FND-01 derived-artifact validation."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1]; STAGE=OWNER/'successors/delamination-chronology-v1'
OUT=OWNER/'docs/results/2026/11-20'; sys.path.insert(0,str(STAGE))
sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import audit as domain
import record
from analyze_delamination_chronology import FREEZE,STUDY,AUDIT


def emit(name,value,check):
    path=OUT/('delamination-chronology-'+name+'.json')
    if check:
        if path.read_bytes()!=record.encoded(value): raise ValueError('exact check differs:'+name)
    else: record.exclusive(path,value)


def negative(check=False):
    original=record.load(STAGE/'results/study.json'); tapes=record.read_tape(original['tape'])
    assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    assert record.strings(domain.verify(original,FREEZE,STUDY))==record.load(STAGE/'results/audit.json')
    def future_support(d,t):
        i=next(i for i,v in enumerate(t[0]['rows']) if v[3] is not None); t[0]['rows'][i][0]=i+1
    def carry_reset(d,t):
        v=next(v for v in t[0]['rows'] if v[0]>v[1] and v[4] is not None); v[1]=v[0]
    def target_early(d,t):
        v=next(v for v in t[0]['rows'] if v[2]>=0); v[2]-=1
    def erase_crossing(d,t):
        v=next(v for v in t[0]['rows'] if v[2]>=0 and t[0]['rows'][v[2]][7]!=v[7]); v[2]=-1
    def clip(d,t):
        v=next(v for v in t[1]['rows'] if v[4] is not None and record.Q(v[4])<0); v[4]='0'
    def score(d,t):
        v=next(v for v in d['records'][0]['scores'] if v['left']['count'] and v['left']['mean_absolute_error_mm']!=['0','0'])
        v['left']['mean_absolute_error_mm']=['0','0']
    mutations=[('missing-source-record',lambda d,t:d['records'].pop()),('missing-proof-row',lambda d,t:t[0]['rows'].pop()),
        ('reset-support-uses-future',future_support),('carry-history-erased',carry_reset),('target-before-horizon',target_early),
        ('crossing-target-erased',erase_crossing),('negative-carry-rate-clipped',clip),('favourable-score-invented',score),
        ('source-feature-fingerprint-forged',lambda d,t:d['records'][0].update(causal_observation_sha256='0'*64)),
        ('physical-switch-promoted',lambda d,t:d['records'][0]['transitions'][0].update(exact_physical_switch_cycle_known=True)),
        ('physical-material-law-promoted',lambda d,t:d.update(physical_material_law_identified=True)),
        ('wrong-rate-unit',lambda d,t:d['unit_roles'].update(growth_rate='mm'))]
    checks=[]
    for name,mutate in mutations:
        fake,altered=copy.deepcopy(original),copy.deepcopy(tapes); mutate(fake,altered)
        assert fake!=original or altered!=tapes
        raw=record.encoded(altered); fake['tape'].update(canonical_sha256=record.digest(raw),canonical_bytes=len(raw))
        try: domain.verify(fake,FREEZE,STUDY,supplied_tapes=altered)
        except ValueError as error:
            checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'chronology_domain_rejection','message':str(error)}]})
        else: raise AssertionError('corruption admitted:'+name)
    result={'status':'PASS','positive_baseline_recomputed':True,'complete_report_corruptions_refused':len(checks),
        'checks':checks,'checker_sha256':record.sha(Path(__file__)),'study_sha256':STUDY,'audit_sha256':AUDIT,
        'tampered_canonical_tape_identity_recomputed_before_domain_check':True,'exceptions_counted':['ValueError']}
    emit('negative',result,check); print({'status':'PASS','complete_report_corruptions_refused':len(checks)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    p=record.checked(FREEZE); target=OUT/'delamination-chronology-fnd.json'
    created=record.load(target)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    specs=[('freeze',STAGE/'freeze.json'),('study',STAGE/'results/study.json'),('tape',STAGE/'results/tape.json.gz'),
        ('audit',STAGE/'results/audit.json'),('analysis',OUT/'delamination-chronology-analysis.json'),
        ('points',OUT/'delamination-chronology-points.csv.gz'),('scores',OUT/'delamination-chronology-scores.csv')]
    limits=p['limits']+[
        'Source:Jensen,Carreras,Bak,Lindgaard(2023),Mendeley Data v1,DOI10.17632/gj69dy4pcp.1,CC BY4.0 https://creativecommons.org/licenses/by/4.0/. Raw files unchanged at prior owner;new windows/targets/scores are derived modifications without endorsement.',
        'Compressed scientific tape binds both compressed bytes and canonical decompressed bytes in the study report. Point CSV gzip identity and canonical table identity are both bound in analysis. No new dataset or raw-body copy.']
    artifacts,checks=[],[]
    def errors(obj):
        found=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=p['unit_roles']: found+=[{'code':'chronology_units','path':'units'}]
        if obj['producer_version']!='sha256:'+FREEZE: found+=[{'code':'chronology_producer','path':'producer_version'}]
        return found
    for name,payload in specs:
        obj={'schema_version':'0.1.0','artifact_id':'AE-05:delamination-chronology:1.0.0:'+name,'project_id':'AE-05',
            'artifact_type':'ChronologicalDelaminationForecastEvidence','producer_version':'sha256:'+FREEZE,
            'payload_schema':'ae05/delamination-chronology/'+name+'/1.0.0','payload_path':str(payload.relative_to(OWNER)),
            'payload_sha256':record.sha(payload),'units':p['unit_roles'],'evidence_class':'derived',
            'provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,
                'source_refs':['https://doi.org/10.17632/gj69dy4pcp.1','urn:sha256:'+record.sha(record.PARENT/'results/study.json')],
                'parent_artifact_ids':[]},'limitations':limits}
        assert not errors(obj),errors(obj)
        path=OUT/('delamination-chronology-'+name+'.artifact.json')
        if check: assert path.read_bytes()==record.encoded(obj)
        else: record.exclusive(path,obj)
        artifacts.append({'path':path.name,'sha256':record.sha(path)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash': fake['payload_sha256']='0'*64
            elif kind=='producer': fake['producer_version']='main'
            else: fake['units']['growth_rate']='mm'
            found=errors(fake); assert found
            checks.append({'artifact':name,'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'structured_tamper_refusals':len(checks),'checks':checks,
        'new_dataset_issued':False,'FND_source_changed':False,'physical_validation':False,
        'source_DOI':'10.17632/gj69dy4pcp.1','source_bodies_reused_in_place':True,'new_physical_measurements':0}
    emit('fnd',result,check); print({'status':'PASS','artifacts':len(artifacts),'structured_tamper_refusals':len(checks)})


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['negative','contracts']); parser.add_argument('--check',action='store_true')
    args=parser.parse_args(); globals()[args.mode](args.check)
