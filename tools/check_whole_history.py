"""Domain-level report forgeries and derived FND-01 artifact identities."""
import argparse
from collections import Counter
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/whole-history-fit-v1.0.1';OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import history_records as record
import history_audit as domain
FREEZE='45bf85061be106fa16094fb27964f04d1e3d138eedd86298fb02636bde372623'

def negative(check=False):
    p=record.checked(FREEZE);original=record.load(STAGE/'results/study.json');_,proofs=record.read_covers(STAGE/'results/lower-proofs.json.gz')
    domain.verify(original,proofs,p,FREEZE,Counter())
    def complete(d):return next(c for c in d['cases'] if c['eligible'])
    def corrupt_proof(d,ps):
        proof=ps[0]['proof']
        if proof['kind']=='PARAMETER_COVER':proof['leaves'].pop()
        else:proof['left_product'][0]='-1'
    mutations=[
        ('missing-source-row',lambda d,ps:d['cases'].pop()),
        ('wrong-cycle-unit',lambda d,ps:d.update(cycle_unit='s')),
        ('wrong-surface-coordinate',lambda d,ps:d['coordinates_mm'].__setitem__(2,'3/5')),
        ('runout-relabelled-as-failure',lambda d,ps:next(c for c in d['cases'] if c['source_life_status']=='REPORTED_LOWER_BOUND').update(source_life_status='REPORTED_VALUE')),
        ('incomplete-history-admitted',lambda d,ps:next(c for c in d['cases'] if not c['eligible']).update(eligible=True)),
        ('source-time-rewritten',lambda d,ps:complete(d)['source_cycle_tokens'].__setitem__(0,'0')),
        ('closed-endpoint-as-finite',lambda d,ps:complete(d)['fit']['witness'].update(u='0')),
        ('zero-timing-span',lambda d,ps:complete(d)['fit']['witness'].update(span_cycles='0')),
        ('predicted-time-forged',lambda d,ps:complete(d)['fit']['witness']['predicted_cycles'][0].__setitem__(0,'0')),
        ('lower-certificate-deleted',lambda d,ps:next(c for c in d['cases'] if c['fit'] and c['fit']['positive_adjustment_lower_bound'])['fit'].update(lower_proof_index=None)),
        ('global-exclusion-proof-corrupted',corrupt_proof),
        ('physical-law-promotion',lambda d,ps:d['limits'].update(material_growth_law_identified=True))]
    checks=[]
    for name,mutate in mutations:
        fake=copy.deepcopy(original);altered=copy.deepcopy(proofs);mutate(fake,altered);assert fake!=original or altered!=proofs
        raw=record.encoded(altered);fake['lower_proof_payload_sha256']=record.digest(raw);fake['lower_proof_payload_bytes']=len(raw)
        try:domain.verify(fake,altered,p,FREEZE,Counter())
        except (AssertionError,ValueError,KeyError,IndexError,TypeError) as error:checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'domain_rejection','exception_type':type(error).__name__}]})
        else:raise AssertionError('forgery accepted:'+name)
    obj={'status':'PASS','positive_baseline_verified':True,'complete_report_corruptions_refused':len(checks),'checks':checks,
        'checker_sha256':record.sha(Path(__file__)),'study_sha256':record.sha(STAGE/'results/study.json'),'proof_container_sha256':record.sha(STAGE/'results/lower-proofs.json.gz')}
    path=OUT/'whole-history-repair-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(obj)
    else:record.write(path,obj)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks)})

def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE);path=OUT/'whole-history-repair-fnd.json';created=record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    specs=[('freeze',STAGE/'freeze.json'),('source-binding',STAGE/'source-binding.json'),('study',STAGE/'results/study.json'),('lower-proofs',STAGE/'results/lower-proofs.json.gz'),('audit',STAGE/'results/audit.json'),('analysis',OUT/'whole-history-repair-analysis.json')]
    units={'surface_coordinate':'mm','cycles':'cycle','shape_parameter':'1','relative_adjustment':'1'};artifacts=[];checks=[]
    def errors(obj):
        found=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=units:found+=[{'code':'whole_history_units','path':'units'}]
        return found
    for name,payload in specs:
        obj={'schema_version':'0.1.0','artifact_id':'AE-05:whole-history-fit:1.0.1:'+name,'project_id':'AE-05','artifact_type':'WholeHistoryTimingEvidence',
            'producer_version':'sha256:'+FREEZE,'payload_schema':'ae05/whole-history-fit/'+name+'/1.0.1','payload_path':str(payload.relative_to(OWNER)),'payload_sha256':record.sha(payload),'units':units,'evidence_class':'derived',
            'provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':['urn:sha256:'+FREEZE,'urn:sha256:'+record.sha(STAGE/'source-binding.json')],'parent_artifact_ids':[]},
            'limitations':['Same43already exposed NASA Table I rows;38complete five-event histories,5incomplete abstentions. Retrospective whole-history fitting,not a forecast or untouched holdout.',
                'Uniform cycle-coordinate adjustment bounds are conditional on the stated surface-power timing family and exact serialized integer centers. No publisher rounding intervals,physical uncertainty or sampling confidence.',
                'Finite upper witnesses and whole-domain lower certificates enclose an infimum. Closed endpoints are relaxations;unresolved gaps remain unresolved. Shared theory/Decimal primitives are not a formal proof or independent source review.',
                'Final-life values never enter fitting;42reported lives and1lower-bound status remain. Partial/lost/fracture-before-reach fields are never imputed.',
                'No material Paris exponent,crack-depth law,blade transfer,native predictor admission,component life,inspection limit,physical validation,publication or operating authority. FND identity is not scientific acceptance.']}
        assert not errors(obj),errors(obj);target=OUT/('whole-history-repair-'+name+'.artifact.json')
        if check:assert target.read_bytes()==record.encoded(obj)
        else:record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['surface_coordinate']='m'
            found=errors(fake);assert found;checks.append({'artifact':name,'tamper':kind,'rejected':True,'structured_errors':found})
    obj={'status':'PASS','created_at':created,'artifacts':artifacts,'checks':checks,'structured_tamper_refusals':len(checks),'new_observation_dataset_claimed':False,'independent_physical_source_review':False,'FND_source_changed':False}
    if check:assert path.read_bytes()==record.encoded(obj)
    else:record.write(path,obj)
    print({'status':'PASS','FND_artifacts':len(artifacts),'structured_tamper_refusals':len(checks)})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['negative','contracts']);p.add_argument('--check',action='store_true');a=p.parse_args();globals()[a.mode](a.check)
