"""Exact source/claim readback and portable descriptive tail tables."""

import argparse
from collections import Counter
import csv
from decimal import Decimal as D
from fractions import Fraction as F
import hashlib
import io
import json
from math import comb
from pathlib import Path

HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1];OUT=OWNER/'docs/results/2026/11-18'
FREEZE='05ce8b858ac511b5fa4909a119ccd140270aa8302638c469fc383819bfdc0693'
STUDY='6b6c95672c5ab6f771467f79a569a9576bb6acbad07511993d5db9d4e947289e'


def load(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def finite(x):return D(x).is_finite()


def analyze(study):
    checks=0
    def require(condition,message):
        nonlocal checks
        checks+=1
        if not condition:raise ValueError(message)
    require(study['status']=='PASS' and study['source_record_count']==len(study['source_records'])==101,'source denominator changed')
    require(study['source_identity_kind']=='row_column_locators_only','physical identity promoted')
    entries=study['source_records'];require(len({r['source_entry_id'] for r in entries})==101,'source locator duplicated')
    values=[]
    for row in entries:
        require(row['physical_unit_id'] is None,'physical unit identity fabricated')
        require(type(row['printed_life_thousand_cycles']) is int and row['printed_life_thousand_cycles']>0 and row['life_cycles']==1000*row['printed_life_thousand_cycles'],'life unit conversion changed')
        require(row['reported_event']=='rupture_as_described_by_NIST' and row['raw_censoring_process_verified'] is False,'outcome provenance promoted')
        values.append(row['life_cycles'])
    counts=Counter(values);summary=study['summary']
    require(summary=={'minimum_cycles':min(values),'maximum_cycles':max(values),'sum_cycles':sum(values),'distinct_printed_lifetimes':len(counts),
                     'duplicate_value_multiplicities':{str(k):v for k,v in sorted(counts.items()) if v>1}},'printed-list summary changed')
    for key in ('minimum_stress_amplitude_mean_or_R_inferred','empirical_model_selected','fit_is_independent_validation',
                'empirical_tail_confidence_claims_admitted','physical_model_validation','qualified_material_or_component_life','new_untouched_holdout'):
        require(study[key] is False,'unsupported claim promoted:'+key)
    require(study['new_physical_tests']==0 and study['new_published_source_records']==101,'observation/experiment count changed')
    require({r['purpose'] for r in study['blocked_use_verdicts']}=={'causal_rul','qualified_fatigue_curve','blade_life'} and all(r['status']=='REFUSED' for r in study['blocked_use_verdicts']),'source use gate weakened')
    psi=F('0.45359237')*F('9.80665')/F('.0254')**2
    require(F(study['reported_maximum_stress_Pa_exact'])==21000*psi,'maximum stress unit conversion changed')
    fitted=study['fitted_families'];require(set(fitted)=={'lognormal','weibull'},'fit family changed')
    for family in fitted.values():
        require(all(finite(family[k]) for k in ('AIC','BIC','log_likelihood_per_cycle_density')),'nonfinite fit')
        require(abs(F(family['AIC'])-(4-2*F(family['log_likelihood_per_cycle_density'])))<F(1,10**50),'AIC identity changed')
    require(D(fitted['lognormal']['sigma_ln_cycles'])>0 and D(fitted['weibull']['scale_cycles'])>0,'nonpositive model scale')
    require(D(fitted['weibull']['shape_score_residual']).copy_abs()<=D('1e-35'),'shape score failed')
    lo,hi=map(D,fitted['weibull']['shape_root_bracket']);shape=D(fitted['weibull']['shape'])
    require(0<lo<=shape<=hi,'numerical shape bracket unordered')
    probabilities=[F(1,1000),F(1,100),F(1,20),F(1,10)];confidences=[F(9,10),F(19,20),F(99,100)]
    qs=study['model_quantiles'];require([F(r['failure_probability_exact']) for r in qs]==probabilities,'model tail matrix changed')
    for row in qs:
        require(row['empirical_tail_validation'] is False and all(finite(row[k]) and D(row[k])>0 for k in ('lognormal_cycles','weibull_cycles')),'tail coordinate or claim changed')
    orders=study['hypothetical_order_support'];keys=[(F(r['failure_probability_exact']),F(r['confidence_target_exact'])) for r in orders]
    require(len(keys)==12 and set(keys)=={(p,c) for p in probabilities for c in confidences},'rank-support matrix changed')
    for row in orders:
        p=F(row['failure_probability_exact']);c=F(row['confidence_target_exact']);n=len(values)
        def tail(k):return sum((comb(n,j)*p**j*(1-p)**(n-j) for j in range(k,n+1)),F(0))
        rank=row['largest_supported_rank_under_iid_continuous'];coverage=1-(1-p)**n
        require(row['hypothetical_n']==101 and F(row['sample_minimum_coverage_exact'])==coverage,'hypothetical minimum coverage changed')
        if rank is None:
            require(coverage<c and row['status']=='NO_POSITIVE_RANK_SUPPORT' and row['rank_coverage_exact'] is None and row['nominal_printed_order_coordinate_cycles'] is None,'unsupported rank promoted')
        else:
            require(1<=rank<=n and tail(rank)>=c and (rank==n or tail(rank+1)<c),'rank is not maximal supported index')
            require(F(row['rank_coverage_exact'])==tail(rank) and row['nominal_printed_order_coordinate_cycles']==sorted(values)[rank-1],'nominal order coordinate differs')
        need=row['minimum_iid_n_for_sample_minimum'];require((1-p)**need<=1-c<(1-p)**(need-1),'sample-size minimality changed')
        require(row['empirical_confidence_claim_admitted'] is False,'hypothetical confidence promoted to empirical')
    first=qs[0];target=next(r for r in orders if r['failure_probability_exact']=='1/1000' and r['confidence_target_exact']=='19/20')
    return {'status':'PASS','source_entries':101,'distinct_printed_values':len(counts),'reported_maximum_stress_MPa':float(F(study['reported_maximum_stress_Pa_exact'])/10**6),
            'source_minimum_cycles':min(values),'source_maximum_cycles':max(values),'conditional_tail_coordinates':qs,
            'descriptive_AIC_weibull_minus_lognormal':float(F(fitted['weibull']['AIC'])-F(fitted['lognormal']['AIC'])),
            '0_1percent_quantile_lognormal_over_weibull':float(F(first['lognormal_cycles'])/F(first['weibull_cycles'])),
            'hypothetical_sample_minimum_coverage_at_0_1percent':float(F(target['sample_minimum_coverage_exact'])),
            'hypothetical_n_for_95percent_0_1percent_tail':target['minimum_iid_n_for_sample_minimum'],
            'hypothetical_rank_outcomes':dict(Counter(r['status'] for r in orders)),
            'exact_rational_grouped_readback_predicates':checks,'new_physical_tests':0,'new_untouched_holdout':False,
            'raw_file_byte_authenticity_verified':False,'physical_model_validation':False,'qualified_material_or_component_life':False}


def table(rows):
    fields=list(rows[0]);stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    data=stream.getvalue().encode();decoded=list(csv.DictReader(io.StringIO(data.decode())))
    if len(decoded)!=len(rows):raise ValueError('CSV row omitted')
    checks=0
    for a,z in zip(rows,decoded):
        for key in fields:
            if z[key]!=('' if a[key] is None else str(a[key])):raise ValueError('CSV field changed')
            checks+=1
    return data,checks


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    if sha(HERE/'freeze.json')!=FREEZE or sha(HERE/'results/study.json')!=STUDY:raise ValueError('external frozen outcome differs')
    study=load(HERE/'results/study.json');result=analyze(study);outputs=[];fields=0
    for filename,key in [('nist-fatigue-source-records.csv','source_records'),('nist-fatigue-model-tails.csv','model_quantiles'),('nist-fatigue-order-support.csv','hypothetical_order_support')]:
        data,count=table(study[key]);outputs.append((OUT/filename,data));fields+=count
    result['CSV_field_readbacks']=fields;outputs.append((OUT/'nist-fatigue-tail-analysis.json',(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()))
    for path,data in outputs:
        if args.check:
            if path.read_bytes()!=data:raise ValueError('analysis/table drift:'+str(path))
        else:
            with path.open('xb') as stream:stream.write(data)
    print(json.dumps({k:v for k,v in result.items() if k!='conditional_tail_coordinates'}))


if __name__=='__main__':main()
