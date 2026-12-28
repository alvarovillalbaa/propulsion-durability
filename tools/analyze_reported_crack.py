"""Exact typed source tables and outward descriptive life-fraction displays."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/reported-crack-growth-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import record
FREEZE='3952a784e3a7931477f52c422f09d44c5837ed1462a6bdecee4fcef61826b330'
STUDY='97744ac9ac3c49aee3f45b4b94bf7f82dbfdf7802fc3224b7e2b8652f55a2894'
AUDIT='8fb8465e8a3f645a62a41fdbc77edb3eaa07bb3e47bf5c0011e85b396e98143f'


def display(q,upper=False,places=6):
    q=Q(q);scale=10**places;n=-((-q.numerator*scale)//q.denominator) if upper else q.numerator*scale//q.denominator
    sign='-' if n<0 else '';n=abs(n);return sign+str(n//scale)+'.'+str(n%scale).zfill(places)


def csv_bytes(rows):
    f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);return f.getvalue().encode()


def analyze():
    record.checked(FREEZE);assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    s=record.load(STAGE/'results/study.json');assert record.load(STAGE/'results/audit.json')['study_sha256']==STUDY
    rows=[]
    for r in s['rows']:
        flat={k:v for k,v in r.items() if k!='source_fields'}
        for field,data in r['source_fields'].items():
            for k,v in data.items():flat[field+'__'+k]='' if v is None else v
        rows.append(flat)
    ratios=[]
    for r in s['ratio_summaries']:
        ratios.append({**r,'minimum_fraction_percent_lower_out6':display(100*Q(r['minimum_fraction_exact'])),
            'maximum_fraction_percent_upper_out6':display(100*Q(r['maximum_fraction_exact']),True)})
    def flattened(items):return [{k:'' if v is None else v for k,v in x.items()} for x in items]
    tables={'reported-crack-records.csv':rows,'reported-crack-thresholds.csv':flattened(s['thresholds']),
        'reported-crack-secants.csv':flattened(s['intervals']),'reported-crack-ratios.csv':ratios}
    payloads={n:csv_bytes(r) for n,r in tables.items()}
    result={'version':record.VERSION,'status':'PASS','pins':{'freeze':FREEZE,'study':STUDY,'audit':AUDIT},'counts':s['counts'],'ratio_display':ratios,
        'corner_rows_with_at_least_90_percent_at_0_1mm':sum(Q(r['fraction_exact'])>=Q(9,10) for r in s['corner_fractions']),
        'CSV':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'rows':len(tables[n])} for n,b in payloads.items()},
        'units':{'surface_coordinate':'mm','maximum_net_section_stress':'MPa','load_ratio':'1','cycles':'cycle','life_fraction':'1','surface_secant':'mm/cycle','source_B':'1/cycle'},
        'new_measurements':0,'physical_uncertainty_bounds':False,'physical_specimen_IDs_authenticated':False,'causal_predictor_admission':False,
        'scope':'Source-exposed retrospective descriptors;posthoc mechanism tags and full failure life never become early predictive features;no fatigue-law fit or material transfer.'}
    return result,tables,payloads


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();result,tables,payloads=analyze()
    payloads['reported-crack-analysis.json']=record.encoded(result)
    for n,b in payloads.items():
        if a.check:assert (OUT/n).read_bytes()==b,n
        else:
            with (OUT/n).open('xb') as f:f.write(b)
    print({'status':'PASS','tables':{n:len(r) for n,r in tables.items()},'CSV_cells':sum(len(r) for rows in tables.values() for r in rows)})
