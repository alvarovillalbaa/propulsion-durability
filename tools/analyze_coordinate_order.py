"""Complete exact scope,point,finite-difference and availability tables."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import gzip
import hashlib
import io
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1]; STAGE=OWNER/'successors/coordinate-order-v1'; OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE)); import record; import sources
FREEZE='6d5f9276851ecc1410353f8c9a74229f47cf8fc2bc061652317fc4a77edfb467'
STUDY='45bcbc40cb0ec0ecc98c7abc6d9239f28d829d44a231471c0e35db040faf3618'
AUDIT='996aba0306867adfeaf99162b8566c1f9fdf92e469f3c7c17a19e7c9d46e7cf8'
RATE_STATUSES=['FORCED_FLAT','ZERO_GROWTH_ATTAINABLE','STRICTLY_POSITIVE_FOR_ALL_PATHS','SOURCE_END_BEFORE_HORIZON','REPORTED_BLOCK_END_BEFORE_HORIZON']
def flat(x,prefix='',out=None):
    out={} if out is None else out
    if isinstance(x,dict):
        for k,v in x.items(): flat(v,prefix+'_'+k if prefix else k,out)
    elif isinstance(x,list):
        for i,v in enumerate(x): flat(v,prefix+'_'+str(i),out)
        if not x: out[prefix]='[]'
    else: out[prefix]=x
    return out
def csv_bytes(rows):
    columns=list(dict.fromkeys(k for r in rows for k in r)); stream=io.StringIO(newline='')
    writer=csv.DictWriter(stream,columns,lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode(),[{k:r.get(k,'') for k in columns} for r in rows]
def analyze():
    p=record.checked(FREEZE); r=record.load(STAGE/'results/study.json'); a=record.load(STAGE/'results/audit.json')
    if record.sha(STAGE/'results/study.json')!=STUDY or record.sha(STAGE/'results/audit.json')!=AUDIT or a['study_sha256']!=STUDY or a['summary']!=r['counts']: raise ValueError('outcome identity')
    tape=record.read_binding(STAGE,r['tape']); cohort={s['record_id']:s for s in sources.cohort(True)}; fits=[]; points=[]; demonstrations=[]; groups=Counter()
    for f,t in zip(r['scope_fits'],tape,strict=True):
        if f['scope_id']!=t['scope_id']: raise ValueError('scope/tape identity')
        row=flat({k:v for k,v in f.items() if k not in ['rate_statuses','attainment_demonstrations']})
        row.update({'rate_'+s:f['rate_statuses'].get(s,0) for s in RATE_STATUSES}); fits.append(row)
        rows=cohort[f['record_id']]['rows']
        for i,L,U,j,lo,hi in t['rows']:
            if j<0:
                target_N=duration=glo=ghi=rlo=rhi=None; status='SOURCE_END_BEFORE_HORIZON' if f['scope_kind']=='WHOLE_RECORD' else 'REPORTED_BLOCK_END_BEFORE_HORIZON'
            else:
                target_N=rows[j][0]; duration=target_N-rows[i][0]; glo,ghi=Q(lo,20000),Q(hi,20000); rlo,rhi=glo/duration,ghi/duration
                status='FORCED_FLAT' if hi==0 else 'ZERO_GROWTH_ATTAINABLE' if lo==0 else 'STRICTLY_POSITIVE_FOR_ALL_PATHS'
            points.append({'scope_id':f['scope_id'],'record_id':f['record_id'],'scope_kind':f['scope_kind'],'source_index':i,'N_cycles':rows[i][0],
                'reported_block':rows[i][2],'raw_coordinate_mm_exact':str(Q(rows[i][3],10000)),
                'latent_lower_mm_exact':str(Q(L,20000)),'latent_upper_mm_exact':str(Q(U,20000)),'pointwise_width_mm_exact':str(Q(U-L,20000)),
                'target_source_index':j if j>=0 else None,'target_N_cycles':target_N,'actual_horizon_cycles':duration,
                'minimum_increment_mm_exact':str(glo) if glo is not None else None,'maximum_increment_mm_exact':str(ghi) if ghi is not None else None,
                'minimum_average_rate_mm_per_cycle_exact':str(rlo) if rlo is not None else None,'maximum_average_rate_mm_per_cycle_exact':str(rhi) if rhi is not None else None,
                'target_status':status,'retrospective':True,'measurement_uncertainty_calibrated':False})
            groups[f['scope_kind'],status]+=1
        for d in f['attainment_demonstrations']: demonstrations.append({'scope_id':f['scope_id'],'record_id':f['record_id'],**d})
    grouped=[{'scope_kind':kind,'status':status,'roles':groups[kind,status]} for kind in ['WHOLE_RECORD','REPORTED_BLOCK'] for status in RATE_STATUSES]
    tables={'coordinate-order-scopes.csv':fits,'coordinate-order-budgets.csv':[flat(s) for s in r['allowance_screens']],
        'coordinate-order-points.csv.gz':points,'coordinate-order-demonstrations.csv':demonstrations,
        'coordinate-order-whole-block.csv':r['whole_block_comparisons'],'coordinate-order-cohort.csv':r['records'],'coordinate-order-rate-groups.csv':grouped}
    payloads={}; logical={}
    for name,rows in tables.items():
        raw,tables[name]=csv_bytes(rows); logical[name]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
        if len(raw)>16777216: raise ValueError('16MiB canonical CSV cap')
        payloads[name]=gzip.compress(raw,mtime=0) if name.endswith('.gz') else raw
    budget_groups=[]
    for B in ['0','1/20000','1/100','1/10','1']:
        chosen=[s for s in r['allowance_screens'] if s['allowance_mm']==B]
        budget_groups.append({'allowance_mm':B,'scopes':len(chosen),'statuses':dict(Counter(s['status'] for s in chosen))})
    whole=[f for f in r['scope_fits'] if f['scope_kind']=='WHOLE_RECORD']
    obj={'status':'PASS','version':record.VERSION,'pins':{'freeze':FREEZE,'study':STUDY,'audit':AUDIT},'counts':r['counts'],
        'rate_statuses':r['rate_statuses'],'screen_statuses':r['screen_statuses'],'positive_minimum_scopes':sum(Q(f['minimum_uniform_allowance_mm'])>0 for f in r['scope_fits']),
        'whole_record_fits':whole,'whole_block_comparisons':r['whole_block_comparisons'],'budget_groups':budget_groups,'rate_groups':grouped,
        'CSV':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'rows':len(tables[n]),'canonical_sha256':logical[n]['sha256'],'canonical_bytes':logical[n]['bytes']} for n,b in payloads.items()},
        'CSV_rows':sum(len(v) for v in tables.values()),'CSV_cells':sum(len(r) for v in tables.values() for r in v),
        'new_physical_measurements':0,'source_coordinates_replaced':False,'measurement_uncertainty_calibrated':False,'causal_or_prospective_estimator':False,'physical_validation':False,
        'scope':'Exact retrospective nondecreasing signed-coordinate class. Average-rate signs follow the premise;neither metrology nor physical irreversibility is validated. All raw sources and older forecasts stay unchanged.','limits':p['limits']}
    return obj,tables,payloads
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--check',action='store_true'); a=parser.parse_args(); obj,tables,payloads=analyze(); payloads['coordinate-order-analysis.json']=record.encoded(obj)
    for n,b in payloads.items():
        if a.check:
            if n.endswith('.gz'):
                with gzip.open(OUT/n,'rb') as stream: existing=stream.read(16777217)
                if existing!=gzip.decompress(b): raise ValueError('logical CSV readback:'+n)
            elif (OUT/n).read_bytes()!=b: raise ValueError('analysis readback:'+n)
        else:
            with (OUT/n).open('xb') as stream: stream.write(b)
    print({'status':'PASS','tables':{n:len(v) for n,v in tables.items()},'CSV_rows':obj['CSV_rows'],'CSV_cells':obj['CSV_cells']})
