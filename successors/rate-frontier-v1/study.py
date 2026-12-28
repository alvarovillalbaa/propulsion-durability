"""Complete rate/error frontiers and explicit minimum-rate path witnesses."""
import argparse
from collections import Counter
from fractions import Fraction as F
import time
import kernel
import record
import sources


def run(p,pin,mode):
    began=time.monotonic();parent=record.load(record.OWNER/p['parent_report']);cfg=record.load(record.OWNER/p['parent_inputs']);old={r['scope_id']:r for r in parent['scope_fits']}
    records=[];scopes=[];inverses=[];tape=[];point_checks=0
    for source in sources.cohort():
        rid=source['record_id'];rows=source['rows'];records.append({k:source[k] for k in ['record_id','raw_sha256','source_numeric_sha256']}|{'source_rows':len(rows),'source_blocks':len(source['groups'])})
        definitions=[('WHOLE_RECORD',None,0,len(rows))]+[('REPORTED_BLOCK',rows[a][2],a,b) for a,b in source['groups']]
        for kind,block,first,end in definitions:
            sid=rid+(':whole' if block is None else ':block:'+str(block));N=[F(r[0]) for r in rows[first:end]];A=[r[3] for r in rows[first:end]]
            curve=kernel.frontier(N,A,p['frontier']['maximum_unique_oracle_calls_per_scope'])
            if curve['monotone_floor_mm']!=F(old[sid]['minimum_uniform_allowance_mm']):raise ValueError('old monotone minimum parity')
            demonstrations=[]
            def carry(role,v,e):
                nonlocal point_checks
                z=kernel.path(N,A,v,e);pid=sid+':'+role
                tape.append({'path_id':pid,'scope_id':sid,'rate_cap_mm_per_cycle':v,'allowance_mm':e,'coordinates_mm':z})
                point_checks+=len(z)
                return {'path_id':pid,'coordinate_sha256':record.digest(z),'source_rows':len(z),'maximum_error_mm':max(abs(x-F(y,10000)) for x,y in zip(z,A,strict=True))}
            for fraction in p['demonstration_rate_fractions_of_Vmax']:
                v=F(fraction)*curve['Vmax_mm_per_cycle'];e=kernel.oracle(N,A,v)['minimum_allowance_mm'];w=carry('demonstration:'+fraction,v,e)
                if w['maximum_error_mm']!=e:raise ValueError('minimum allowance not attained')
                demonstrations.append({'fraction_of_Vmax':fraction,'rate_cap_mm_per_cycle':v,'minimum_allowance_mm':e,**w})
            for budget in cfg['allowance_sensitivities_mm']:
                card={'scope_id':sid,'allowance_mm':F(budget),**kernel.inverse(curve,budget),'attaining_path':None}
                if card['status']=='EXACT_MINIMUM_RATE':card['attaining_path']=carry('inverse:'+budget,card['minimum_rate_mm_per_cycle'],F(budget))
                inverses.append(card)
            scopes.append({'scope_id':sid,'record_id':rid,'scope_kind':kind,'reported_block':block,'first_source_index':first,'last_source_index':end-1,'source_rows':end-first,
                'source_time_coordinate_sha256':record.digest(list(zip(N,A,strict=True))),**curve,'attainment_demonstrations':demonstrations,'retrospective':True})
            if time.monotonic()-began>p['phase_wall_seconds']:raise ValueError('primary wall budget')
        print({'record':rid,'scopes':len(scopes),'exact_frontiers':sum(s['exact_frontier_closed'] for s in scopes)},flush=True)
    binding=record.witnesses(tape,mode,p)
    counts={'source_records':len(records),'source_rows':sum(r['source_rows'] for r in records),'source_blocks':sum(r['source_blocks'] for r in records),
        'scopes':len(scopes),'scope_point_roles':sum(s['source_rows'] for s in scopes),'oracle_calls':sum(s['oracle_calls'] for s in scopes),
        'finite_frontier_intervals':sum(len(s['segments']) for s in scopes),'exact_frontiers':sum(s['exact_frontier_closed'] for s in scopes),
        'unresolved_frontier_intervals':sum(s['unresolved_intervals'] for s in scopes),'tail_certificates':len(scopes),'inverse_roles':len(inverses),
        'inverse_statuses':dict(Counter(c['status'] for c in inverses)),'carried_paths':len(tape),'attaining_path_point_checks':point_checks}
    if (counts['source_rows'],counts['source_blocks'],len(scopes),len(inverses),counts['scope_point_roles'])!=(16777,46,48,240,33554):raise ValueError('complete matrix denominator')
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'parent_report_sha256':record.sha(record.OWNER/p['parent_report']),
        'records':records,'scopes':scopes,'inverse_cards':inverses,'witness_binding':binding,'counts':counts,'unit_roles':p['unit_roles'],'limits':p['limits']}


if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('action',choices=['capture','replay']);cli.add_argument('--freeze-sha256',required=True);cli.add_argument('--study-sha256');a=cli.parse_args()
    p=record.checked(a.freeze_sha256);path=record.STAGE/'results/study.json';obj=run(p,a.freeze_sha256,a.action)
    if a.action=='capture':record.write(path,obj)
    elif record.sha(path)!=a.study_sha256 or path.read_bytes()!=record.encoded(obj):raise ValueError('strict primary replay')
    print({'status':'PASS','study_sha256':record.sha(path),'counts':obj['counts']})
