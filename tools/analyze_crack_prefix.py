"""Exact prediction/score tables and outward descriptive summaries."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/crack-prefix-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import record
FREEZE='bee824bc63fdb1cde2c248485e058d28016092150ff8703f3924f6bae045b870'
STUDY='24f1bf118c508d97f38c5a2a3f18379e814026a8052ee00290dfff02fd9c5f88'
AUDIT='0ae7534081d3816797dede99054f78bcfb57b3fc196a07ecaa567cc89eb17686'


def display(q,upper=False,places=6):
    q=Q(q);scale=10**places;n=-((-q.numerator*scale)//q.denominator) if upper else q.numerator*scale//q.denominator
    sign='-' if n<0 else '';n=abs(n);return sign+str(n//scale)+'.'+str(n%scale).zfill(places)


def csv_bytes(rows):
    f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);return f.getvalue().encode()


def analyze():
    record.checked(FREEZE);assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    s=record.load(STAGE/'results/study.json');assert record.load(STAGE/'results/audit.json')['study_sha256']==STUDY
    features=[]
    for f in s['features']:
        p=f['payload'];features.append({'record_id':f['record_id'],'prefix_status':f['prefix_status'],'payload_sha256':f['payload_sha256'] or '',
            'N_at_0_1mm_exact':'' if p is None else p['events'][0]['cycles_exact'],'N_at_0_2mm_exact':'' if p is None else p['events'][1]['cycles_exact']})
    cases=[]
    for c in s['cases']:
        flat={k:v for k,v in c.items() if k not in ['prediction','evaluation']};p=c['prediction'];e=c['evaluation']
        flat['prefix_sha256']=flat['prefix_sha256'] or '';flat['cutoff_cycles_exact']='' if p is None else p['cutoff_cycles_exact']
        for k in ['elapsed_cycles','reach_cycles']:
            for i,side in enumerate(['lower','upper']):flat['predicted_'+k+'_'+side+'_exact']='' if p is None else p[k][i]
        for k,v in e.items():
            if k in ['error_cycles','elapsed_relative_absolute_error','total_relative_absolute_error']:
                for i,side in enumerate(['lower','upper']):flat[k+'_'+side+'_exact']='' if v is None else v[i]
            else:flat[k]='' if v is None else v
        cases.append(flat)
    units=[]
    for u in s['unit_summaries']:
        m=u['maximum_elapsed_relative_absolute_error'];units.append({'record_id':u['record_id'],'arm':u['arm'],'scorable_target_count':u['scorable_target_count'],
            'max_elapsed_relative_error_lower_exact':'' if m is None else m[0],'max_elapsed_relative_error_upper_exact':'' if m is None else m[1],
            'all_scorable_elapsed_within_10_percent':'' if u['all_scorable_elapsed_within_10_percent'] is None else u['all_scorable_elapsed_within_10_percent']})
    metrics=[]
    for arm,v in s['summaries'].items():
        selected=[u for u in s['unit_summaries'] if u['arm']==arm]
        row={'arm':arm,'scheduled':v['scheduled'],'observed_reach_scores':v['status_counts'].get('OBSERVED_REACH_SCORED',0),
            'fracture_before_reach_unscored':v['status_counts'].get('FRACTURE_BEFORE_REACH_UNSCORED',0),'lost_outcome_unscored':v['status_counts'].get('MEASUREMENT_LOST_UNSCORED',0),
            'missing_prefix':v['status_counts'].get('MISSING_PREFIX',0),'elapsed_within_10_percent':v['elapsed_diagnostics'].get('WITHIN_10_PERCENT',0),
            'elapsed_outside_10_percent':v['elapsed_diagnostics'].get('OUTSIDE_10_PERCENT',0),'total_within_10_percent':v['total_diagnostics'].get('WITHIN_10_PERCENT',0),
            'total_outside_10_percent':v['total_diagnostics'].get('OUTSIDE_10_PERCENT',0),'total_within_but_elapsed_outside':v['total_within_but_elapsed_outside'],
            'rows_with_scorable_targets':sum(u['scorable_target_count']>0 for u in selected),'all_scorable_targets_pass_rows':sum(u['all_scorable_elapsed_within_10_percent'] is True for u in selected),
            'rows_with_three_scorable_targets':sum(u['scorable_target_count']==3 for u in selected),
            'all_three_scorable_targets_pass_rows':sum(u['scorable_target_count']==3 and u['all_scorable_elapsed_within_10_percent'] is True for u in selected)}
        for name in ['elapsed','total']:
            pair=v['mean_'+name+'_relative_absolute_error'];row['mean_'+name+'_relative_error_lower_exact']=pair[0];row['mean_'+name+'_relative_error_upper_exact']=pair[1]
            row['mean_'+name+'_relative_error_percent_lower_out6']=display(100*Q(pair[0]));row['mean_'+name+'_relative_error_percent_upper_out6']=display(100*Q(pair[1]),True)
        metrics.append(row)
    strata=[]
    for st in s['posthoc_strata']:
        strata.append({'arm':st['arm'],'posthoc_source_mechanism':st['posthoc_source_mechanism'],'scheduled':st['scheduled'],
            'scorable':st['status_counts'].get('OBSERVED_REACH_SCORED',0),'elapsed_within_10_percent':st['elapsed_diagnostics'].get('WITHIN_10_PERCENT',0),
            'elapsed_outside_10_percent':st['elapsed_diagnostics'].get('OUTSIDE_10_PERCENT',0),'total_within_but_elapsed_outside':st['total_within_but_elapsed_outside']})
    tables={'crack-prefix-features.csv':features,'crack-prefix-cases.csv':cases,'crack-prefix-units.csv':units,'crack-prefix-metrics.csv':metrics,'crack-prefix-strata.csv':strata}
    payloads={n:csv_bytes(rows) for n,rows in tables.items()}
    result={'version':record.VERSION,'status':'PASS','pins':{'freeze':FREEZE,'study':STUDY,'audit':AUDIT},'counts':s['counts'],'metric_display':metrics,
        'future_isolation':{k:v for k,v in s['future_isolation'].items() if k!='checks'},
        'CSV':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'rows':len(tables[n])} for n,b in payloads.items()},
        'new_measurements':0,'independent_source_transcription_review':False,'physical_uncertainty_bounds':False,'native_predictor_training_or_scoring':False,
        'scope':'Fixed source-conditional surface-reach timing comparison;all future metadata excluded from anonymous inputs;descriptive diagnostics,not calibration,physical life or independent validation.'}
    return result,tables,payloads


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();obj,tables,payloads=analyze();payloads['crack-prefix-analysis.json']=record.encoded(obj)
    for n,b in payloads.items():
        if a.check:assert (OUT/n).read_bytes()==b,n
        else:
            with (OUT/n).open('xb') as f:f.write(b)
    print({'status':'PASS','tables':{n:len(r) for n,r in tables.items()},'CSV_cells':sum(len(r) for rows in tables.values() for r in rows)})
