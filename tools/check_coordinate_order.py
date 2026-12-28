"""Real full-report and logical-proof corruptions;portable evidence envelopes."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys
import analyze_coordinate_order as presentation
record=presentation.record; OWNER,STAGE,OUT=presentation.OWNER,presentation.STAGE,presentation.OUT
FREEZE,STUDY=presentation.FREEZE,presentation.STUDY
def negative(check=False):
    path=OUT/'coordinate-order-negative.json'
    if check:
        r=record.load(path); record.checked(FREEZE)
        if r['status']!='PASS' or r['checker_sha256']!=record.sha(Path(__file__)) or r['study_sha256']!=STUDY or not r['positive_baseline_recomputed']: raise ValueError('negative receipt identity')
        if (r['whole_report_corruptions_refused'],r['logical_tape_corruptions_refused'],len(r['checks']))!=(8,4,12) or not all(c['rejected'] and c['structured_errors'] for c in r['checks']): raise ValueError('negative receipt coverage')
        print({'status':'PASS','negative_receipt_checks':12,'corruptions_reexecuted':False}); return
    import audit
    original=record.load(STAGE/'results/study.json'); original_tape=record.read_binding(STAGE,original['tape']); audit.verify(original,FREEZE,STUDY)
    positive=next(i for i,f in enumerate(original['scope_fits']) if f['minimum_uniform_allowance_mm']!='0')
    changes=[('missing-scope',lambda d:d['scope_fits'].pop()),
        ('zero-minimum-promotion',lambda d:d['scope_fits'][positive].update(minimum_uniform_allowance_mm='0')),
        ('critical-coordinate-rewrite',lambda d:d['scope_fits'][positive]['critical_pair'].update(left_coordinate_mm='0')),
        ('block-as-whole-record',lambda d:d['scope_fits'][1].update(scope_kind='WHOLE_RECORD')),
        ('calibrated-noise-promotion',lambda d:d.update(measurement_uncertainty_calibrated=True)),
        ('online-estimator-promotion',lambda d:d.update(causal_or_prospective_estimator=True)),
        ('physical-healing-promotion',lambda d:d.update(physical_healing_or_error_mechanism_identified=True)),
        ('wrong-coordinate-unit',lambda d:d['unit_roles'].update(coordinate='m'))]
    checks=[]
    for label,change in changes:
        fake=copy.deepcopy(original); change(fake)
        if fake==original: raise ValueError('no-op report mutation')
        try: audit.verify(fake,FREEZE,STUDY)
        except ValueError as e: checks.append({'case':label,'kind':'whole-report','rejected':True,'structured_errors':[{'code':'report_domain_mismatch','message':str(e)}]})
        else: raise ValueError('report corruption accepted:'+label)
    valid=next(i for i,row in enumerate(original_tape[0]['rows']) if row[3]>=0 and row[4]>0)
    proof_changes=[('pointwise-lower-shift',lambda t:t[0]['rows'][0].__setitem__(1,t[0]['rows'][0][1]+1)),
        ('target-index-shift',lambda t:t[0]['rows'][valid].__setitem__(3,t[0]['rows'][valid][3]+1)),
        ('strict-growth-erased',lambda t:t[0]['rows'][valid].__setitem__(4,0)),
        ('missing-point',lambda t:t[0]['rows'].pop())]
    for label,change in proof_changes:
        fake=copy.deepcopy(original_tape); change(fake)
        try: audit.verify(original,FREEZE,STUDY,fake)
        except ValueError as e: checks.append({'case':label,'kind':'logical-tape','rejected':True,'structured_errors':[{'code':'tape_domain_mismatch','message':str(e)}]})
        else: raise ValueError('logical proof corruption accepted:'+label)
    result={'status':'PASS','positive_baseline_recomputed':True,'whole_report_corruptions_refused':8,'logical_tape_corruptions_refused':4,'checks':checks,
        'checker_sha256':record.sha(Path(__file__)),'study_sha256':STUDY,'exceptions_counted':['ValueError']}
    record.write(path,result); print({'status':'PASS','whole_report_corruptions_refused':8,'logical_tape_corruptions_refused':4})
def contracts(check=False):
    sys.path.insert(0,str(OWNER.parent/'research-contracts/src')); from research_contracts import validate,verify_payloads
    p=record.checked(FREEZE); path=OUT/'coordinate-order-fnd.json'; created=record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    parent=record.load(OUT/'delamination-chronology-study.artifact.json')['artifact_id']; units=p['unit_roles']; prefix='successors/coordinate-order-v1/'; artifacts=[]; checks=[]
    def errors(obj):
        found=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=units: found.append({'code':'coordinate_order_unit_contract','path':'units'})
        return found
    for label,payload in [('freeze',prefix+'freeze.json'),('source-binding',prefix+'source-binding.json'),('study',prefix+'results/study.json'),
        ('audit',prefix+'results/audit.json'),('tape',prefix+'results/tape.json.gz'),('analysis','docs/results/2026/11-20/coordinate-order-analysis.json'),('protocol',prefix+'protocol.json')]:
        obj={'schema_version':'0.1.0','artifact_id':'AE-05:coordinate-order:1.0.0:'+label,'project_id':'AE-05','artifact_type':'RetrospectiveCoordinateConsistencyEvidence',
            'producer_version':'sha256:'+FREEZE,'payload_schema':'ae05/coordinate-order/'+label+'/1.0.0','payload_path':payload,'payload_sha256':record.sha(OWNER/payload),
            'units':dict(units),'evidence_class':'derived','provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,
                'source_refs':[prefix+'reference.md','successors/delamination-block-v1/source-review.json','https://doi.org/10.17632/gj69dy4pcp.1'],
                'parent_artifact_ids':[parent]},'limitations':p['limits']}
        found=errors(obj)
        if found: raise ValueError(found)
        target=OUT/('coordinate-order-'+label+'.artifact.json')
        if check:
            if target.read_bytes()!=record.encoded(obj): raise ValueError('FND readback:'+label)
        else: record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash': fake['payload_sha256']='0'*64
            elif kind=='producer': fake['producer_version']='main'
            else: fake['units']['coordinate']='m'
            found=errors(fake)
            if not found: raise ValueError('FND corruption accepted')
            checks.append({'id':label,'tamper':kind,'rejected':True,'structured_errors':found})
    binding=record.load(STAGE/'results/study.json')['tape']; record.read_binding(STAGE,binding); transitive=[]
    for field,bad in [('gzip_bytes',binding['gzip_bytes']+1),('canonical_bytes',binding['canonical_bytes']+1),('canonical_sha256','0'*64)]:
        fake=copy.deepcopy(binding); fake[field]=bad
        try: record.read_binding(STAGE,fake)
        except ValueError as e: transitive.append({'field':field,'rejected':True,'structured_errors':[{'code':'tape_binding_mismatch','message':str(e)}]})
        else: raise ValueError('transitive tape binding accepted')
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'structured_tamper_refusals':len(checks),'checks':checks,
        'transitive_tape_refusals':len(transitive),'transitive_checks':transitive,'new_dataset_issued':False,'FND_source_changed':False,'physical_validation':False,'measurement_uncertainty_calibrated':False}
    if check:
        if path.read_bytes()!=record.encoded(result): raise ValueError('FND receipt readback')
    else: record.write(path,result)
    print({'status':'PASS','artifacts':len(artifacts),'structured_tamper_refusals':len(checks),'transitive_tape_refusals':len(transitive)})
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['negative','contracts']); parser.add_argument('--check',action='store_true'); a=parser.parse_args(); globals()[a.mode](a.check)
