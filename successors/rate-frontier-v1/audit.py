"""Suffix pair oracle,whole-interval certificates and backward path recovery."""
import argparse
from collections import Counter
from fractions import Fraction as F
import time
import record
import sources


def require(ok,why):
    if not ok:raise ValueError(why)


def plane_value(c,v):return F(c['intercept_mm'])+F(c['slope_cycles'])*v


def drawdown(y):
    low=y[-1];index=len(y)-1;best=F(0);pair=(0,0)
    for i in range(len(y)-1,-1,-1):
        if y[i]<=low:low,index=y[i],i
        value=y[i]-low
        if value>best or value==best and (i,index)<pair:best,pair=value,(i,index)
    return best,pair


def oracle(N,y,v):
    require(v>=0,'audit rate domain');d,pair=drawdown(y)
    active={'kind':'DRAW_DOWN','left_index':pair[0],'right_index':pair[1],'intercept_mm':str(d/2),'slope_cycles':'0'};best=d/2
    high=y[-1]-v*N[-1];index=len(y)-1
    for i in range(len(y)-2,-1,-1):
        current=y[i]-v*N[i];candidate=(high-current)/2
        if candidate>best or candidate==best and active['kind']=='RISE_CAP' and (i,index)<(active['left_index'],active['right_index']):
            best=candidate;active={'kind':'RISE_CAP','left_index':i,'right_index':index,'intercept_mm':str((y[index]-y[i])/2),'slope_cycles':str(-(N[index]-N[i])/2)}
        if current>=high:high,index=current,i
    return best,active


def validate_plane(c,N,y,floor):
    i,j=c['left_index'],c['right_index'];require(type(i) is type(j) is int and 0<=i<=j<len(y),'pair indices')
    if c['kind']=='DRAW_DOWN':require(F(c['intercept_mm'])==floor and F(c['slope_cycles'])==0 and (y[i]-y[j])/2==floor,'drawdown affine witness')
    else:require(c['kind']=='RISE_CAP' and i<j and F(c['intercept_mm'])==(y[j]-y[i])/2 and F(c['slope_cycles'])==-(N[j]-N[i])/2,'rise affine witness')


def recovered_path(N,y,v,e):
    lows=[];highs=[]
    for i,value in enumerate(y):
        lo,hi=value-e,value+e
        if i:lo=max(lo,lows[-1]);hi=min(hi,highs[-1]+v*(N[i]-N[i-1]))
        require(lo<=hi,'reachable box empty');lows.append(lo);highs.append(hi)
    z=[F(0)]*len(y);z[-1]=lows[-1]
    for i in range(len(y)-2,-1,-1):
        z[i]=max(lows[i],z[i+1]-v*(N[i+1]-N[i]));require(z[i]<=min(highs[i],z[i+1]),'backward feasible recovery')
    return z


def verify(report,pin,study_pin):
    began=time.monotonic();p=record.checked(pin);parent=record.load(record.OWNER/p['parent_report']);old={r['scope_id']:r for r in parent['scope_fits']};cfg=record.load(record.OWNER/p['parent_inputs'])
    require(report['status']=='PASS' and report['version']==record.VERSION and report['freeze_sha256']==pin,'header')
    require(report['parent_report_sha256']==record.sha(record.OWNER/p['parent_report']) and report['unit_roles']==p['unit_roles'] and report['limits']==p['limits'],'parent/units/limits')
    require(len(report['scopes'])==48 and len(report['inverse_cards'])==240,'complete scope/inverse matrix')
    tape=record.read_witnesses(report['witness_binding'],p);paths={r['path_id']:r for r in tape};require(len(paths)==len(tape),'unique path IDs')
    cards_by_scope={}
    for c in report['inverse_cards']:cards_by_scope.setdefault(c['scope_id'],[]).append(c)
    records=[];cursor=0;oracle_checks=endpoint_checks=path_points=closed=unresolved=intervals=0;used_paths=set();statuses=Counter()
    for source in sources.cohort(True):
        rid=source['record_id'];rows=source['rows'];records.append({k:source[k] for k in ['record_id','raw_sha256','source_numeric_sha256']}|{'source_rows':len(rows),'source_blocks':len(source['groups'])})
        definitions=[('WHOLE_RECORD',None,0,len(rows))]+[('REPORTED_BLOCK',rows[a][2],a,b) for a,b in source['groups']]
        for kind,block,first,end in definitions:
            sid=rid+(':whole' if block is None else ':block:'+str(block));r=report['scopes'][cursor];cursor+=1
            for key,value in {'scope_id':sid,'record_id':rid,'scope_kind':kind,'reported_block':block,'first_source_index':first,'last_source_index':end-1,'source_rows':end-first,'retrospective':True}.items():require(r[key]==value,'scope source:'+key)
            N=[F(x[0]) for x in rows[first:end]];y=[F(x[3],10000) for x in rows[first:end]];A=[x[3] for x in rows[first:end]]
            require(r['source_time_coordinate_sha256']==record.digest(list(zip(N,A,strict=True))),'scope numeric hash')
            floor,pair=drawdown(y);floor/=2;V=max([F(0)]+[max(F(0),(b-a)/(t-s)) for a,b,s,t in zip(y,y[1:],N,N[1:])])
            require(F(r['monotone_floor_mm'])==floor==F(old[sid]['minimum_uniform_allowance_mm']) and F(r['Vmax_mm_per_cycle'])==V,'tail and old minimum')
            validate_plane(r['drawdown_constraint'],N,y,floor)
            require(r['drawdown_constraint']['left_index']==pair[0] and r['drawdown_constraint']['right_index']==pair[1],'canonical drawdown witness')
            require(F(r['tail_start_rate'])==V and F(r['tail_allowance_mm'])==floor and r['complete_nonnegative_rate_domain_covered'] is True,'whole tail domain')
            query_rates=[F(q['rate_cap_mm_per_cycle']) for q in r['queries']]
            require(query_rates==sorted(set(query_rates)) and query_rates[0]==0 and query_rates[-1]==V and len(query_rates)==r['oracle_calls']<=512,'frontier oracle accounting')
            for q,v in zip(r['queries'],query_rates,strict=True):
                optimum,active=oracle(N,y,v);require(q['minimum_allowance_mm']==str(optimum) and q['active_constraint']==active,'suffix oracle optimality');oracle_checks+=1
            require(F(r['zero_cap_minimum_mm'])==oracle(N,y,F(0))[0],'zero cap minimum')
            edge=F(0);unknown=0
            for segment in r['segments']:
                left,right=map(F,[segment['start_rate'],segment['end_rate']]);require(left==edge and left<right<=V,'complete finite rate partition');edge=right
                lo,hi=oracle(N,y,left)[0],oracle(N,y,right)[0];endpoint_checks+=2
                if segment['status']=='EXACT_AFFINE':
                    active=segment['active_constraint'];validate_plane(active,N,y,floor)
                    require(plane_value(active,left)==lo and plane_value(active,right)==hi and F(segment['maximum_gap_mm'])==0,'whole-interval affine equality')
                else:
                    require(segment['status']=='UNRESOLVED_CONVEX_BOUNDS','interval type');unknown+=1;support=segment['lower_supports'];require(len(support)==2,'support denominator')
                    for c in support:validate_plane(c,N,y,floor)
                    require(plane_value(support[0],left)==lo and plane_value(support[1],right)==hi,'endpoint supports')
                    chord=segment['upper_chord'];require(plane_value(chord,left)==lo and plane_value(chord,right)==hi,'convex chord')
                    ma,mb=map(F,[support[0]['slope_cycles'],support[1]['slope_cycles']]);require(ma<mb,'unresolved slope order')
                    x=(F(support[0]['intercept_mm'])-F(support[1]['intercept_mm']))/(mb-ma)
                    require(left<x<right and F(segment['maximum_gap_mm'])==plane_value(chord,x)-plane_value(support[0],x)>0,'whole-interval gap')
            require(edge==V and r['unresolved_intervals']==unknown and r['exact_frontier_closed']==(unknown==0),'frontier closure/count')
            closed+=not unknown;unresolved+=unknown;intervals+=len(r['segments'])
            if unknown:require(r['oracle_calls']==512,'discovery cap')
            def check_path(meta,v,e,optimal):
                nonlocal path_points
                pid=meta['path_id'];require(pid in paths and pid not in used_paths,'path role identity');used_paths.add(pid);w=paths[pid]
                require(w['scope_id']==sid and F(w['rate_cap_mm_per_cycle'])==v and F(w['allowance_mm'])==e,'path scalar binding')
                z=list(map(F,w['coordinates_mm']));require(len(z)==len(y) and meta['source_rows']==len(y) and record.digest(z)==meta['coordinate_sha256'],'full path bytes')
                require(z==recovered_path(N,y,v,e),'independent box/backward path')
                require(all(abs(a-b)<=e for a,b in zip(z,y,strict=True)) and all(0<=b-a<=v*(t-s) for a,b,s,t in zip(z,z[1:],N,N[1:])),'path boxes and rates')
                error=max(abs(a-b) for a,b in zip(z,y,strict=True));require(F(meta['maximum_error_mm'])==error and (not optimal or error==e),'attainment error');path_points+=len(z)
            require(len(r['attainment_demonstrations'])==4,'demonstration denominator')
            for fraction,demo in zip(p['demonstration_rate_fractions_of_Vmax'],r['attainment_demonstrations'],strict=True):
                v=F(fraction)*V;e=oracle(N,y,v)[0]
                require(demo['fraction_of_Vmax']==fraction and F(demo['rate_cap_mm_per_cycle'])==v and F(demo['minimum_allowance_mm'])==e,'registered demo role');check_path(demo,v,e,True)
            cards=cards_by_scope.get(sid,[]);require(len(cards)==5,'inverse budget denominator')
            for budget,c in zip(cfg['allowance_sensitivities_mm'],cards,strict=True):
                e=F(budget);require(c['scope_id']==sid and F(c['allowance_mm'])==e,'inverse allowance identity');state=c['status'];statuses[state]+=1
                if state=='INFEASIBLE_ANY_RATE':require(e<floor and c['minimum_rate_mm_per_cycle'] is None and c['attaining_path'] is None and c['lower_witness_constraint']==r['drawdown_constraint'],'universal rate infeasibility')
                elif state=='EXACT_MINIMUM_RATE':
                    v=F(c['minimum_rate_mm_per_cycle']);require(v>=0 and e>=floor,'inverse domain');check_path(c['attaining_path'],v,e,False)
                    if v==0:require(c['lower_witness_constraint'] is None,'nonnegative domain lower endpoint')
                    else:
                        witness=c['lower_witness_constraint'];validate_plane(witness,N,y,floor)
                        require(witness['kind']=='RISE_CAP' and F(witness['slope_cycles'])<0 and plane_value(witness,v)==e,'every smaller cap excluded')
                else:require(state=='UNRESOLVED_RATE_FRONTIER' and unknown>0 and floor<=e<F(r['zero_cap_minimum_mm']) and c['minimum_rate_mm_per_cycle'] is None and c['attaining_path'] is None,'unresolved inverse')
            if time.monotonic()-began>p['phase_wall_seconds']:raise ValueError('audit wall cap')
    require(report['records']==records and cursor==48 and len(used_paths)==len(tape),'complete records/paths')
    counts={'source_records':2,'source_rows':sum(r['source_rows'] for r in records),'source_blocks':sum(r['source_blocks'] for r in records),'scopes':48,'scope_point_roles':33554,
        'oracle_calls':sum(s['oracle_calls'] for s in report['scopes']),'finite_frontier_intervals':intervals,'exact_frontiers':closed,
        'unresolved_frontier_intervals':unresolved,'tail_certificates':48,'inverse_roles':240,'inverse_statuses':dict(statuses),'carried_paths':len(tape),'attaining_path_point_checks':path_points}
    require(report['counts']==counts and counts['source_rows']==16777 and counts['source_blocks']==46,'summary')
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'study_sha256':study_pin,'counts':counts,'frontier_oracle_queries_verified':oracle_checks,
        'interval_endpoint_oracles_verified':endpoint_checks,'full_path_points_verified':path_points,'source_numeric_cells_reparsed':100662,
        'primary_kernel_or_study_imported':False,'shared_pinned_parsers_and_written_convexity_theory':True,'formal_proof_checker':False,'limits':p['limits']}


if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('action',choices=['capture','replay']);cli.add_argument('--freeze-sha256',required=True);cli.add_argument('--study-sha256',required=True);cli.add_argument('--audit-sha256');a=cli.parse_args()
    source=record.STAGE/'results/study.json';path=record.STAGE/'results/audit.json';require(record.sha(source)==a.study_sha256,'external study pin')
    result=verify(record.load(source),a.freeze_sha256,a.study_sha256)
    if a.action=='capture':record.write(path,result)
    else:require(record.sha(path)==a.audit_sha256 and path.read_bytes()==record.encoded(result),'strict audit replay')
    print({'status':'PASS','study_sha256':a.study_sha256,'audit_sha256':record.sha(path),'counts':result['counts']})
