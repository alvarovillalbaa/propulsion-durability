"""Complete all-cap frontier,critical-pair,inverse and carried-path exports."""
import argparse
import csv
from fractions import Fraction as F
import hashlib
import io
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1]
STAGE=OWNER/'successors/rate-frontier-v1'
OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE))
import record
FREEZE='4bf569efd42e1fc6cd8fcd1dd0b2e5689c5f3f192abcc435c2d123bdfd960fa6'
STUDY='2bac6e74e093ba690e063eee75d1ef332cef69198b62361c15701efbe5463e24'
AUDIT='db14a67fec1bed32f95020a57d8c222247f23b0c6afa141d1ab0cc53a8b3343a'


def display(value):
    value=F(value);s=10**12
    def shown(n):return ('-' if n<0 else '')+str(abs(n)//s)+'.'+str(abs(n)%s).zfill(12)
    return [shown((value*s).__floor__()),shown((value*s).__ceil__())]


def analyze():
    p=record.checked(FREEZE);assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    d=record.load(STAGE/'results/study.json');a=record.load(STAGE/'results/audit.json');assert a['status']=='PASS' and a['study_sha256']==STUDY and a['counts']==d['counts']
    tape=record.read_witnesses(d['witness_binding'],p);scopes=[];intervals=[];queries=[];cards=[];metadata={}
    for r in d['scopes']:
        plateau=min([F(r['Vmax_mm_per_cycle'])]+[F(s['start_rate']) for s in r['segments'] if s['status']=='EXACT_AFFINE' and F(s['active_constraint']['slope_cycles'])==0 and F(s['active_constraint']['intercept_mm'])==F(r['monotone_floor_mm'])])
        scopes.append({k:r[k] for k in ['scope_id','record_id','scope_kind','reported_block','source_rows','Vmax_mm_per_cycle','monotone_floor_mm','zero_cap_minimum_mm','oracle_calls','exact_frontier_closed','unresolved_intervals']}|
            {'finite_intervals':len(r['segments']),'earliest_floor_plateau_rate_mm_per_cycle':str(plateau)})
        for i,s in enumerate(r['segments']):
            active=s.get('active_constraint',{})
            intervals.append({'scope_id':r['scope_id'],'interval_index':i,'start_rate':s['start_rate'],'end_rate':s['end_rate'],'status':s['status'],
                'intercept_mm':active.get('intercept_mm',''),'slope_cycles':active.get('slope_cycles',''),'critical_kind':active.get('kind',''),
                'left_local_source_index':active.get('left_index',''),'right_local_source_index':active.get('right_index',''),'maximum_gap_mm':s['maximum_gap_mm']})
        queries += [{'scope_id':r['scope_id'],'rate_cap_mm_per_cycle':q['rate_cap_mm_per_cycle'],'minimum_allowance_mm':q['minimum_allowance_mm'],
                     'critical_kind':q['active_constraint']['kind'],'left_index':q['active_constraint']['left_index'],'right_index':q['active_constraint']['right_index'],
                     'intercept_mm':q['active_constraint']['intercept_mm'],'slope_cycles':q['active_constraint']['slope_cycles']} for q in r['queries']]
        for demo in r['attainment_demonstrations']:metadata[demo['path_id']]=demo
    for c in d['inverse_cards']:
        shown=display(c['minimum_rate_mm_per_cycle']) if c['minimum_rate_mm_per_cycle'] is not None else ['',''];pair=c['lower_witness_constraint'] or {}
        cards.append({'scope_id':c['scope_id'],'allowance_mm':c['allowance_mm'],'status':c['status'],'minimum_rate_mm_per_cycle':c['minimum_rate_mm_per_cycle'] or '',
            'minimum_rate_lower_outward':shown[0],'minimum_rate_upper_outward':shown[1],'critical_kind':pair.get('kind',''),
            'left_local_source_index':pair.get('left_index',''),'right_local_source_index':pair.get('right_index',''),'path_id':c['attaining_path']['path_id'] if c['attaining_path'] else ''})
        if c['attaining_path']:metadata[c['attaining_path']['path_id']]=c['attaining_path']
    paths=[{'path_id':r['path_id'],'scope_id':r['scope_id'],'rate_cap_mm_per_cycle':r['rate_cap_mm_per_cycle'],'allowance_mm':r['allowance_mm'],
            'source_rows':len(r['coordinates_mm']),'coordinate_sha256':metadata[r['path_id']]['coordinate_sha256'],'maximum_error_mm':metadata[r['path_id']]['maximum_error_mm']} for r in tape]
    tables={'rate-frontier-scopes.csv':scopes,'rate-frontier-intervals.csv':intervals,'rate-frontier-queries.csv':queries,'rate-frontier-inverses.csv':cards,'rate-frontier-paths.csv':paths}
    raw={}
    for name,rows in tables.items():
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows);raw[name]=stream.getvalue().encode()
    whole=[r for r in scopes if r['scope_kind']=='WHOLE_RECORD'];whole_ids={r['scope_id'] for r in whole}
    result={'status':'PASS','version':record.VERSION,'freeze_sha256':FREEZE,'study_sha256':STUDY,'audit_sha256':AUDIT,'counts':d['counts'],
            'whole_records':whole,'whole_inverse_cards':[r for r in cards if r['scope_id'] in whole_ids],'CSV_rows':{k:len(v) for k,v in tables.items()},
            'CSV_sha256':{k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},'witness_binding':d['witness_binding'],'limits':d['limits']}
    return result,tables,raw


if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--check',action='store_true');a=cli.parse_args();result,tables,raw=analyze()
    for name,data in raw.items():
        if a.check:assert (OUT/name).read_bytes()==data
        else:
            with (OUT/name).open('xb') as f:f.write(data)
    path=OUT/'rate-frontier-analysis.json'
    if a.check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','CSV_rows':result['CSV_rows'],'counts':result['counts'],'whole_records':result['whole_records'],'whole_inverse_cards':result['whole_inverse_cards']})
