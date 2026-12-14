"""Rebuild complete-source tables and outward diagnostic summaries."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import gzip
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/whole-history-fit-v1.0.1';OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE))
import history_records as record
import history_audit as domain
FREEZE='45bf85061be106fa16094fb27964f04d1e3d138eedd86298fb02636bde372623'
COLUMNS={
 'whole-history-repair-cases.csv':['record_id','eligible','status','source_life_status','minimum_error_lower_cycles','minimum_error_upper_cycles','gap_cycles','reported_span_cycles','relative_lower','relative_upper','u','offset_cycles','span_cycles','iterations','oracle_nodes','oracle_unknown_calls','lower_proof_kind'],
 'whole-history-repair-events.csv':['record_id','coordinate_mm','source_token','source_status','predicted_lower_cycles','predicted_upper_cycles','residual_lower_cycles','residual_upper_cycles'],
 'whole-history-repair-exclusions.csv.gz':['case_index','record_id','budget_cycles','proof_kind','leaf','u_lower','u_upper','dual_kind','lower_pair','upper_pair']}

def outward(value,upper=False,places=6):
    x=Q(value)*10**places;n=-((-x.numerator)//x.denominator) if upper else x.numerator//x.denominator
    return ('-' if n<0 else '')+str(abs(n)//10**places)+'.'+str(abs(n)%10**places).zfill(places)

def analyze():
    p=record.checked(FREEZE);report=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json');raw,proofs=record.read_covers(STAGE/'results/lower-proofs.json.gz')
    counts=Counter();summary=domain.verify(report,proofs,p,FREEZE,counts)
    assert audit['status']=='PASS' and audit['study_sha256']==record.sha(STAGE/'results/study.json') and audit['summary']==summary and audit['counts']==dict(counts)
    tables={n:[] for n in COLUMNS};examples=[]
    def add(name,values):tables['whole-history-repair-'+name].append(dict(zip(COLUMNS['whole-history-repair-'+name],values,strict=True)))
    for index,case in enumerate(report['cases']):
        fit=case['fit'];rid=case['record_id'];pair=fit['minimum_error_interval_cycles'] if fit else ['',''];w=fit['witness'] if fit else {};proof=proofs[fit['lower_proof_index']]['proof'] if fit and fit['lower_proof_index'] is not None else None
        span=Q(case['source_cycle_tokens'][4])-Q(case['source_cycle_tokens'][0]) if fit else '';relative=[Q(v)/span for v in pair] if fit else ['','']
        add('cases.csv',[rid,case['eligible'],case['status'],case['source_life_status'],*pair,fit['numerical_gap_cycles'] if fit else '',span,*relative,
            *[w.get(k,'') for k in ['u','offset_cycles','span_cycles']],fit['iterations'] if fit else '',fit['oracle_nodes'] if fit else '',fit['oracle_calls'].get('UNKNOWN',0) if fit else '',proof['kind'] if proof else ''])
        for j,(coordinate,token,status) in enumerate(zip(report['coordinates_mm'],case['source_cycle_tokens'],case['source_reach_statuses'],strict=True)):
            predicted=w['predicted_cycles'][j] if fit else ['',''];residual=[Q(v)-Q(token) for v in predicted] if fit else ['','']
            add('events.csv',[rid,coordinate,token,status,*predicted,*residual])
        if proof:
            leaves=proof.get('leaves',[{}])
            for j,leaf in enumerate(leaves):
                dual=leaf.get('dual',{});add('exclusions.csv.gz',[index,rid,proof['budget_cycles'],proof['kind'],j,leaf.get('left',''),leaf.get('right',''),dual.get('kind',''),str(dual.get('lower_pair',dual.get('pair',''))),str(dual.get('upper_pair',''))])
        if fit:examples.append({'record_id':rid,'lower_cycles':pair[0],'upper_cycles':pair[1],'lower_cycles_outward':outward(pair[0]),'upper_cycles_outward':outward(pair[1],True),
            'relative_lower':str(relative[0]),'relative_upper':str(relative[1]),'relative_lower_outward':outward(relative[0]),'relative_upper_outward':outward(relative[1],True),'gap_cycles_outward':outward(fit['numerical_gap_cycles'],True)})
    payloads={}
    for name,rows in tables.items():
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=COLUMNS[name],lineterminator='\n');writer.writeheader();writer.writerows(rows);payloads[name]=stream.getvalue().encode()
    result={'status':'PASS','version':record.VERSION,'pins':{n:record.sha(STAGE/n) for n in ['freeze.json','source-binding.json','results/study.json','results/audit.json','results/lower-proofs.json.gz']},
        'counts':summary,'audit_counts':dict(counts),'source_reach_statuses':dict(Counter(s for c in report['cases'] for s in c['source_reach_statuses'])),
        'source_life_statuses':dict(Counter(c['source_life_status'] for c in report['cases'])),'examples':examples,
        'smallest_adjustment':min(examples,key=lambda e:Q(e['upper_cycles'])),'largest_adjustment':max(examples,key=lambda e:Q(e['lower_cycles'])),
        'largest_relative_adjustment':max(examples,key=lambda e:Q(e['relative_lower'])),'largest_numerical_gap_cycles':str(max(Q(c['fit']['numerical_gap_cycles']) for c in report['cases'] if c['fit'])),
        'CSV':{n:{'uncompressed_sha256':record.digest(v),'data_rows':len(tables[n])} for n,v in payloads.items()},'lower_proof_payload_sha256':record.digest(raw),'lower_proof_payload_bytes':len(raw),
        'limits':p['limits'],'new_measurements':0,'operating_authority':'none'}
    return result,tables,payloads

def main(check):
    result,_,payloads=analyze();payloads['whole-history-repair-analysis.json']=record.encoded(result)
    for name,raw in payloads.items():
        path=OUT/name
        if check:assert (gzip.decompress(path.read_bytes()) if name.endswith('.gz') else path.read_bytes())==raw,name
        elif name.endswith('.gz'):record.write_covers(path,raw)
        else:
            with path.open('xb') as f:f.write(raw)
    print({'status':'PASS','counts':result['counts'],'CSV':result['CSV'],'smallest':result['smallest_adjustment'],'largest':result['largest_adjustment']})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)
