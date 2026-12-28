"""Complete chronology/paired-score tables; no primary observer imported."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import gzip
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1]; STAGE=OWNER/'successors/delamination-chronology-v1'
OUT=OWNER/'docs/results/2026/11-20'; sys.path.insert(0,str(STAGE))
import inherited
import record
FREEZE='4e3e79ea1ee5a2ef5b85313ed4378c3851a48413bc8c2eec157d95e72d6d0a88'
STUDY='968519e0447f65b63167e6a79462abee694dd3b674d8415dd707d805e4219e99'
AUDIT='8f5bbc8d64ef0a7e63ae25a2e5e827bdb662eb6a0b86200d9cb22dd579992a15'


def decimal(value,lower,digits=6):
    scaled=Q(value)*10**digits
    integer=scaled.numerator//scaled.denominator if lower else -((-scaled).numerator//(-scaled).denominator)
    sign,magnitude=('-' if integer<0 else ''),abs(integer)
    return f'{sign}{magnitude//10**digits}.{magnitude%10**digits:0{digits}d}'
def interval(value): return ['NA','NA'] if value is None else [decimal(value[0],True),decimal(value[1],False)]
def csv_bytes(rows):
    output=io.StringIO(newline=''); writer=csv.DictWriter(output,list(rows[0]),lineterminator='\n')
    writer.writeheader(); writer.writerows(rows); return output.getvalue().encode()
def gzip_bytes(raw):
    output=io.BytesIO()
    with gzip.GzipFile(fileobj=output,mode='wb',filename='',mtime=0) as stream: stream.write(raw)
    return output.getvalue()


def analyze():
    p=record.checked(FREEZE); report=record.load(STAGE/'results/study.json'); audit=record.load(STAGE/'results/audit.json')
    assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    assert report['freeze_sha256']==audit['freeze_sha256']==FREEZE and report['status']==audit['status']=='PASS'
    assert audit['study_sha256']==record.sha(STAGE/'results/study.json') and audit['summary']==report['counts']
    tapes=record.read_tape(report['tape']); _,files,_,_=record.sources(); api=inherited.secondary()
    points,scores,blocks,coverage,transitions=[],[],[],[],[]; statuses=Counter()
    for given,tape,item in zip(report['records'],tapes,files,strict=True):
        rid=given['record_id']; assert rid==tape['record_id']==item['local']
        rows,groups=api.parse((record.PARENT/'source'/rid).read_bytes())
        for i,(row,t) in enumerate(zip(rows,tape['rows'],strict=True)):
            rl,cl,target,reset,carry,rm,cm,segment=t
            horizon=rows[target][0]-row[0] if target>=0 else None
            relation='SOURCE_END_BEFORE_HORIZON' if target<0 else 'SAME_SEGMENT' if tape['rows'][target][7]==segment else 'CROSSES_SEGMENT'
            value={'record_id':rid,'row_index':i,'N_cycles':row[0],'block':row[2],'segment_index':segment,
                'reported_Gmax_Gc_exact':str(row[1]),'coordinate_mm_exact':str(Q(row[3],10000)),
                'published_rate_mm_cycle_exact':str(row[4]),'published_VA_CA_ratio_exact':str(row[5]),
                'reset_left_row':rl,'carry_left_row':cl,'current_right_row':i,'reset_points':i-rl+1,'carry_points':i-cl+1,
                'reset_span_cycles':row[0]-rows[rl][0],'carry_span_cycles':row[0]-rows[cl][0],
                'reset_window_mature':rm,'carry_window_mature':cm,'target_row':target,'target_relation':relation,
                'actual_horizon_cycles':horizon if horizon is not None else 'NA',
                'reported_edges_crossed':tape['rows'][target][7]-segment if target>=0 else 'NA'}
            for arm,rate in [('PERSISTENCE','0'),('RESET_RATE',reset),('CARRY_RATE',carry)]:
                error=Q(row[3]-rows[target][3],10000)+Q(rate)*horizon if target>=0 and rate is not None else None
                value[arm+'_rate_mm_cycle_exact']=rate if rate is not None else 'NA'
                value[arm+'_error_mm_exact']=str(error) if error is not None else 'NA'
            points.append(value)
        coverage.append({'record_id':rid,**given['coverage'],'maximum_actual_horizon_cycles':given['maximum_actual_horizon_cycles']})
        for block in given['blocks']: blocks.append({'record_id':rid,**block})
        for edge in given['transitions']: transitions.append({'record_id':rid,**edge})
        for s in given['scores']:
            v={'record_id':rid,**{k:s[k] for k in ['group','block_index','target_relation','support','arm_left','arm_right','status']},
                'matched_count':s['left']['count']}
            assert s['left']['count']==s['right']['count']
            for key,values in [('left_MAE_mm',s['left']['mean_absolute_error_mm']),('right_MAE_mm',s['right']['mean_absolute_error_mm']),
                ('paired_MAE_gap_mm',s['paired_mean_absolute_error_gap_mm'])]:
                v[key+'_low'],v[key+'_high']=interval(values)
            scores.append(v)
            if s['group']=='BLOCK' and s['target_relation']=='ALL_TARGETS' and s['support']=='ALL_ESTIMATED':
                statuses[(s['arm_left'],s['arm_right'],s['status'])]+=1
    control=report['ambiguous_future_control']
    controls=[{'scope':control['scope'],'cutoff_coordinate_mm':control['cutoff_coordinate_mm'],
        'horizon_cycles':control['horizon_cycles'],'future_rate_1_mm_cycle':control['unannounced_future_rates_mm_per_cycle'][0],
        'future_rate_2_mm_cycle':control['unannounced_future_rates_mm_per_cycle'][1],
        'target_1_mm':control['possible_target_coordinates_mm'][0],'target_2_mm':control['possible_target_coordinates_mm'][1],
        'worst_case_point_error_lower_mm':control['worst_case_point_error_lower_mm'],'actual_material_error_bound':False}]
    tables={'delamination-chronology-points.csv.gz':points,'delamination-chronology-scores.csv':scores,
        'delamination-chronology-blocks.csv':blocks,'delamination-chronology-coverage.csv':coverage,
        'delamination-chronology-transitions.csv':transitions,'delamination-chronology-control.csv':controls}
    payloads={name:gzip_bytes(csv_bytes(rows)) if name.endswith('.gz') else csv_bytes(rows) for name,rows in tables.items()}
    raw=csv_bytes(points); assert len(raw)<8388608
    analysis={'status':'PASS','version':record.VERSION,'freeze_sha256':FREEZE,
        'study_sha256':record.sha(STAGE/'results/study.json'),'audit_sha256':record.sha(STAGE/'results/audit.json'),
        'counts':report['counts'],'coverage':coverage,'record_pair_comparisons':[r for r in scores if r['group']=='RECORD'],
        'block_all_target_all_estimated_outcomes':[{'arm_left':a,'arm_right':b,'status':s,'count':n} for (a,b,s),n in sorted(statuses.items())],
        'CSV_rows':{name:len(rows) for name,rows in tables.items()},'CSV_cells':sum(len(r) for rows in tables.values() for r in rows),
        'point_CSV_canonical_sha256':record.digest(raw),'point_CSV_canonical_bytes':len(raw),
        'display_semantics':'Outward six-decimal arithmetic bounds,not confidence,metrology or independent-specimen intervals.',
        'physical_material_law_identified':False,'prospective_validation':False,'native_predictor_admitted':False,'limits':p['limits']}
    return analysis,tables,payloads


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--check',action='store_true'); args=parser.parse_args()
    analysis,tables,payloads=analyze(); payloads['delamination-chronology-analysis.json']=record.encoded(analysis)
    for name,raw in payloads.items():
        path=OUT/name
        if args.check: assert path.read_bytes()==raw
        else:
            with path.open('xb') as stream: stream.write(raw)
    print({'status':'PASS','CSV_rows':analysis['CSV_rows'],'CSV_cells':analysis['CSV_cells']})
