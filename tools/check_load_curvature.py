"""Check conclusions and portable bindings for the audited AE05 curvature study."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/load-curvature-v1'
OUT = OWNER/'docs/results/2026/11-24'
PREFIX = 'load-curvature-'
NAMES = {'freeze':'freeze.json','study':'results/study.json','audit':'results/audit.json'}
FREEZE = '71bfa350c7ac78d83921d09c73d32c7af2ad1b886e1173412dab15d67d5598a2'
sys.path[:0] = [str(STAGE),str(OWNER.parent/'research-contracts/src')]
import record
from research_contracts import validate, verify_payloads


def verify(value, audit, p, pins, baseline):
    need = record.need
    need(value['status'] == audit['status'] == 'PASS' and value['version'] == record.VERSION and
         value['freeze_sha256'] == audit['freeze_sha256'] == pins['freeze'] and
         audit['study_sha256'] == pins['study'] and audit['counts'] == value['counts'] and
         audit['new_primary_or_optimizer_imported'] is False,'linked independent audit')
    need(value['new_measurements'] == 0 and value['physical_validation'] is audit['physical_validation'] is False and
         value['operating_authority'] == 'none' and value['unregistered_margins_exact'] is False,'research scope')
    need(value['units'] == p['units'] and value['prior_frontier_pins'] == record.PINS,'source and units')
    keys = {(t,s,name) for t,name in baseline for s in p['shapes']}
    need(len(value['cases']) == len(keys) == 60,'all shape cases')
    found, penalties = {}, Counter()
    for row in value['cases']:
        t,shape,name = (row[k] for k in ('margin','shape','scope'))
        key = t,shape,name
        need(key in keys and key not in found,'same unique model roles')
        base = Q(baseline[t,name]['minimum_mm'])
        e = Q(row['minimum_mm'])
        need(Q(row['ordered_minimum_mm']) == base and Q(row['penalty_mm']) == e-base >= 0 and
             Q(row['primal']['E']) == e,'consistent shape optimum')
        found[key] = e
        penalties[shape] += int(e > base)
    counts = value['counts']
    need(counts['strict_penalties'] == {k:v for k,v in penalties.items() if v} and
         sum(counts['strict_penalties'].values()) + sum(counts['unchanged_optima'].values()) == len(keys),
         'complete nested classification')
    benchmark = value['published_paris_comparison']
    need(benchmark['parameters'] == p['paris'] and len(benchmark['rate_enclosure_mm_per_1000']) == 8 and
         len(benchmark['roles']) == audit['benchmark_roles'] == 10,'published comparator cohort')
    for row in benchmark['roles']:
        lo,hi = map(Q,row['literal_parameter_optimum_enclosure_mm'])
        need(0 < lo <= Q(row['midpoint_optimum_mm']) <= hi and hi-lo < Q(1,10**14),'narrow fixed-law enclosure')
    return found


def analysis(value, pins, p, baseline, found):
    rows = []
    for t,name in baseline:
        base = Q(baseline[t,name]['minimum_mm'])
        minima = {s:found[t,s,name] for s in p['shapes']}
        rows.append({'margin':t,'scope':name,'ordered_mm':base,'minimum_mm':minima,
                     'additional_mm':{s:v-base for s,v in minima.items()},
                     'both_curvature_classes_strictly_worse':minima['convex']>base and minima['concave']>base})
    intervals = []
    scopes = list(dict.fromkeys(name for _,name in baseline))
    for name in scopes:
        for left,right in zip(p['margins'],p['margins'][1:]):
            ordered = Q(baseline[right,name]['minimum_mm'])
            lower = {shape:found[left,shape,name]-ordered for shape in p['shapes']}
            assert min(lower.values()) > 0
            intervals.append({'scope':name,'margin_interval':[left,right],'strict_penalty_lower_mm':lower})
    law = value['published_paris_comparison']['roles']
    fixed_curves = []
    for name in dict.fromkeys(row['record'] for row in law):
        cases = [v for v in law if v['record'] == name]
        first,last = cases[0],cases[-1]
        assert first['margin'] == '0' and last['margin'] == '1/2'
        assert first['binding_source_pair'] == last['binding_source_pair']
        origin = Q(first['midpoint_optimum_mm'])
        slope = 2*(Q(last['midpoint_optimum_mm'])-origin)
        padding = Q(first['rate_enclosure_propagation_mm'])
        assert all(Q(row['midpoint_optimum_mm']) == origin+slope*Q(row['margin']) and
                   Q(row['rate_enclosure_propagation_mm']) == padding for row in cases)
        fixed_curves.append({'record':name,'margin_domain':['0','1/2'],'midpoint_rate_allowance_intercept_mm':origin,
                             'midpoint_rate_allowance_slope_mm':slope,'uniform_law_enclosure_radius_mm':padding,
                             'binding_source_pair':first['binding_source_pair']})
    return {'status':'PASS','pins':pins,'counts':value['counts'],'contrasts':rows,
            'fixed_law_comparison':law,'whole_margin_penalty_lower_bounds':intervals,'whole_margin_fixed_law':fixed_curves,
            'physical_validation':False,'new_measurements':0}


def report_refusals(value,audit,p,pins,baseline):
    first = value['cases'][0]
    edits = [
        ('missing_role',{**value,'cases':value['cases'][:-1]},audit,'all shape cases'),
        ('altered_scope',{**value,'cases':[{**first,'scope':'invented'},*value['cases'][1:]]},audit,'same unique model roles'),
        ('altered_allowance',{**value,'cases':[{**first,'minimum_mm':'0'},*value['cases'][1:]]},audit,'consistent shape optimum'),
        ('physical_promotion',{**value,'physical_validation':True},audit,'research scope'),
        ('unlinked_audit',value,{**audit,'study_sha256':'0'*64},'linked independent audit'),
    ]
    output = []
    for label,sample,verification,why in edits:
        try:
            verify(sample,verification,p,pins,baseline)
        except ValueError as exc:
            assert str(exc) == why,label
            output.append({'case':label,'rejected':True,'reason':why})
        else:
            raise ValueError('accepted alternate report '+label)
    return output


def artifacts(p,pins,created):
    parent = record.load(OUT/'rate-sharing-study.artifact.json')
    assert parent['payload_sha256'] == record.PINS['results/study.json']
    assert not validate(parent,'artifact',root=OWNER) and not verify_payloads(parent,root=OWNER)
    revision = 'sha256:'+pins['freeze']
    refs = ['urn:sha256:'+v for v in [*record.PINS.values(),*record.parent.PINS.values()]]
    lineage = {'created_at':created,'producer_revision':revision,'source_refs':refs,'parent_artifact_ids':[parent['artifact_id']]}

    def errors(obj):
        found = validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        for key,v in [('producer_version',revision),('units',p['units']),('provenance',lineage),('evidence_class','derived')]:
            if obj[key] != v:
                found.append({'code':'load_curvature_'+key,'path':key})
        return found

    outputs, rejected = {}, []
    for phase,name in NAMES.items():
        obj = {'schema_version':'0.1.0','artifact_id':f'AE-05:load-curvature:1.0.0:{phase}',
               'artifact_type':'DelaminationNominalLoadCurvature','project_id':'AE-05','producer_version':revision,
               'payload_schema':f'ae05/load-curvature/{phase}/1.0.0','payload_path':str((STAGE/name).relative_to(OWNER)),
               'payload_sha256':pins[phase],'units':p['units'],'provenance':lineage,'evidence_class':'derived',
               'limitations':p['limits']}
        assert not errors(obj)
        outputs[PREFIX+phase+'.artifact.json'] = obj
        for tag,change in [('payload',{'payload_sha256':'0'*64}),('revision',{'producer_version':'main'}),
                           ('units',{'units':{**p['units'],'coordinate_allowance':'m'}}),
                           ('source',{'provenance':{**lineage,'source_refs':refs[:-1]}})]:
            failure = errors({**obj,**change})
            assert failure,(phase,tag)
            rejected.append({'artifact':phase,'case':tag,'rejected':True,'structured_errors':failure})
    return outputs,rejected


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    args = cli.parse_args()
    paths = {n:STAGE/f for n,f in NAMES.items()}
    pins = {n:record.sha(f) for n,f in paths.items()}
    p = record.checked(FREEZE)
    result, audit = [record.load(paths[n]) for n in ('study','audit')]
    _,baseline,_,_,_ = record.source(p)
    found = verify(result,audit,p,pins,baseline)
    summary = analysis(result,pins,p,baseline,found)
    name = PREFIX+'portable.json'
    date = record.load(OUT/name)['created_at'] if args.check else datetime.now(timezone.utc).isoformat()
    output, rejected = artifacts(p,pins,date)
    controls = report_refusals(result,audit,p,pins,baseline)
    output[name] = {'status':'PASS','created_at':date,'pins':pins,'checks':rejected,'report_checks':controls,
                    'analysis_sha256':record.digest(summary),'artifact_sha256':{k:record.digest(v) for k,v in output.items()},
                    'physical_validation':False}
    output[PREFIX+'analysis.json'] = summary
    if not args.check:
        assert all(not (OUT/k).exists() for k in output)
    for k,v in output.items():
        if args.check:
            assert (OUT/k).read_bytes() == record.encoded(v),k
        else:
            record.write(OUT/k,v)
    print(json.dumps({'status':'PASS','envelopes':3,'artifact_refusals':len(rejected),'report_refusals':len(controls)}))


if __name__ == '__main__':
    main()
