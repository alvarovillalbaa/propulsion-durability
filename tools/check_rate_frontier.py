"""Full-report refusals,explicit witness checks and portable derived results."""
import argparse
import copy
from datetime import datetime,timezone
from fractions import Fraction as F
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1]
STAGE=OWNER/'successors/rate-frontier-v1'
OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import record
import audit
from analyze_rate_frontier import FREEZE,STUDY,AUDIT


def path_structure(value):
    if len(value)!=339:raise ValueError('complete witness denominator')
    ids=set()
    for row in value:
        if row['path_id'] in ids:raise ValueError('duplicate path role')
        ids.add(row['path_id'])
        if F(row['rate_cap_mm_per_cycle'])<0 or F(row['allowance_mm'])<0 or not row['coordinates_mm']:raise ValueError('path domains')


def negative(check=False):
    d=record.load(STAGE/'results/study.json');positive=audit.verify(d,FREEZE,STUDY)
    assert positive==record.load(STAGE/'results/audit.json') and record.sha(STAGE/'results/audit.json')==AUDIT
    mutations=[('missing-scope',lambda x:x['scopes'].pop()),('physical-growth-law-promotion',lambda x:x['limits'].update(material_fatigue_law_identified=True)),
        ('rate-unit-forgery',lambda x:x['unit_roles'].update(rate_cap='m/s')),('scope-origin-forgery',lambda x:x['scopes'][0].update(first_source_index=1)),
        ('old-floor-erased',lambda x:x['scopes'][0].update(monotone_floor_mm='0')),('infinite-tail-erased',lambda x:x['scopes'][0].update(complete_nonnegative_rate_domain_covered=False)),
        ('oracle-optimum-forgery',lambda x:x['scopes'][0]['queries'][0].update(minimum_allowance_mm='0')),
        ('whole-interval-support-forgery',lambda x:x['scopes'][0]['segments'][0]['active_constraint'].update(intercept_mm='0')),
        ('inverse-infeasible-approved',lambda x:x['inverse_cards'][0].update(status='EXACT_MINIMUM_RATE',minimum_rate_mm_per_cycle='0')),
        ('minimum-rate-understated',lambda x:x['inverse_cards'][3].update(minimum_rate_mm_per_cycle='0'))]
    checks=[]
    for name,mutate in mutations:
        fake=copy.deepcopy(d);mutate(fake)
        try:audit.verify(fake,FREEZE,STUDY)
        except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError) as e:checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'Bounded_growth_frontier_refused','message':str(e)}]})
        else:raise AssertionError('whole report forgery admitted:'+name)
    p=record.checked(FREEZE);tape=record.read_witnesses(d['witness_binding'],p);path_structure(tape);focused=[]
    for name,mutate in [('missing-path',lambda t:t.pop()),('duplicate-role',lambda t:t[1].update(path_id=t[0]['path_id'])),('negative-rate',lambda t:t[0].update(rate_cap_mm_per_cycle='-1'))]:
        fake=copy.deepcopy(tape);mutate(fake)
        try:path_structure(fake)
        except ValueError as e:focused.append({'case':name,'rejected':True,'structured_errors':[{'code':'Full_witness_tape_refused','message':str(e)}]})
        else:raise AssertionError('invalid witness tape admitted:'+name)
    result={'status':'PASS','positive_complete_independent_audit':True,'complete_report_corruptions_refused':len(checks),'checks':checks,
        'focused_witness_refusals':len(focused),'witness_checks':focused,'checker_sha256':record.sha(Path(__file__)),'study_sha256':STUDY,'audit_sha256':AUDIT}
    path=OUT/'rate-frontier-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks),'focused_witness_refusals':len(focused)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    p=record.checked(FREEZE);d=record.load(STAGE/'results/study.json');tape=record.read_witnesses(d['witness_binding'],p);path_structure(tape)
    path=OUT/'rate-frontier-fnd.json';created=record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    prefix='successors/rate-frontier-v1/'
    payloads=[('freeze',prefix+'freeze.json'),('source-binding',prefix+'source-binding.json'),('study',prefix+'results/study.json'),
              ('paths',prefix+'results/witnesses.json.gz'),('audit',prefix+'results/audit.json'),('analysis','docs/results/2026/11-20/rate-frontier-analysis.json')]
    units=p['unit_roles']
    def errors(x):
        found=validate(x,'artifact',root=OWNER)+verify_payloads(x,root=OWNER)
        if x['units']!=units:found += [{'code':'signed_coordinate_cycle_rate_units','path':'units'}]
        return found
    artifacts=[];checks=[]
    for label,payload in payloads:
        obj={'schema_version':'0.1.0','artifact_id':'AE-05:rate-frontier:1.0.0:'+label,'project_id':'AE-05','artifact_type':'ConditionalBoundedGrowthConsistencyFrontier',
            'producer_version':'sha256:'+FREEZE,'payload_schema':'ae05/rate-frontier/'+label+'/1.0.0','payload_path':payload,'payload_sha256':record.sha(OWNER/payload),
            'units':dict(units),'evidence_class':'derived','provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':['urn:sha256:'+FREEZE],'parent_artifact_ids':[]},
            'limitations':['Same exposed two source files/16777signed image-derived coordinates and all46blocks,not independent new specimens or a protected prospective campaign.',
                'Nondecreasing bounded growth is a mathematical premise. Optimized coordinate allowance and minimum model cap are not sensor calibration,physical growth/fatigue laws,error attribution,healing or approved limits.',
                'Whole-record and independent-block paths impose different constraints. No physical reset,absolute crack origin,geometry/loading/image/clock metrology or specimen serial authentication is established.',
                'All paths and frontiers use future-containing scopes. No causal feature,RUL,life or failure-time prediction,native predictor admission or inspection decision follows.',
                'Exact affine supports and convexity certify continuous parameter intervals;finite samples alone are not the proof. Separate suffix oracle/box-backward recovery shares Fraction,old parsers and written theory. No formal proof checker,hardware,physical validation or operating authority.']}
        assert not errors(obj),errors(obj);target=OUT/('rate-frontier-'+label+'.artifact.json')
        if check:assert target.read_bytes()==record.encoded(obj)
        else:record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['rate_cap']='m/s'
            found=errors(fake);assert found;checks.append({'artifact':label,'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'structured_tamper_refusals':len(checks),'checks':checks,
        'full_paths_reopened':len(tape),'coordinate_values_reopened':sum(len(r['coordinates_mm']) for r in tape),'new_source_dataset_issued':False,'new_measurements':0,'physical_validation':False,'FND_source_changed':False}
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','artifacts':len(artifacts),'structured_tamper_refusals':len(checks)})


if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('mode',choices=['negative','contracts']);cli.add_argument('--check',action='store_true');a=cli.parse_args();globals()[a.mode](a.check)
