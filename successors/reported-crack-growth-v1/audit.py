"""Separate source-token reconstruction and integer/rational accounting."""
import argparse
from collections import Counter
from decimal import Decimal
from fractions import Fraction as F
import record


def typed(token):
    flags = token.startswith('c'); body = token[1:] if flags else token
    if body in ['---', 'b', 'd']:
        return {'token': token, 'status': {'---': 'NOT_REPORTED', 'b': 'FAILED_BEFORE_REACH', 'd': 'MEASUREMENT_LOST'}[body], 'value_exact': None, 'not_typical_corner_annotation': flags}
    lower = body.startswith('>'); body = body[1:] if lower else body
    d = Decimal(body); assert d.is_finite() and d > 0
    return {'token': token, 'status': 'REPORTED_LOWER_BOUND' if lower else 'REPORTED_VALUE', 'value_exact': str(F(d)), 'not_typical_corner_annotation': flags}


def rebuild(raw, cycle_check):
    lines = raw.decode('ascii').splitlines(); header = lines[0].split(',')
    assert header == ['pdf_page','row_on_page','R','Smax_MPa','first_crack','Nf_cycles','N_at_0.1mm','N_at_0.2mm','N_at_0.5mm','N_at_1.0mm','N_at_2.5mm','linear_extent_mm','B_per_cycle','penetration_c_mm']
    rows = []; reaches = []; spans = []; corner = []
    duplicate = [line.split() for line in cycle_check.decode('ascii').splitlines()[1:]]
    assert len(lines)-1 == len(duplicate) == 43
    for i, (line, secondary) in enumerate(zip(lines[1:], duplicate, strict=True)):
        v = line.split(','); assert len(v) == 14 and v[:2]+[v[4]]+v[5:11] == secondary
        page, index = (20, i+1) if i < 22 else (21, i-21)
        assert v[:2] == [str(page), str(index)]
        r, stress = str(F(Decimal(v[2]))), str(F(Decimal(v[3])))
        assert F(r) in [F(1,2),0,F(-1,2),-1] and F(stress)>0 and v[4] in ['C','aC','S','aS','---']
        fields = dict(zip(header[5:], [typed(t) for t in v[5:]], strict=True))
        mechanism = {'C':'CORNER_NO_A_FLAG','aC':'CORNER_WITH_A_FLAG','S':'SURFACE_FIRST','aS':'SURFACE_FIRST','---':'NOT_REPORTED'}[v[4]]
        rid = 'NASA-TN-D-8224:tableI:p'+str(page)+':row'+str(index)
        rows.append({'record_id': rid, 'pdf_page': page, 'row_on_page': index, 'R_exact': r, 'Smax_MPa_exact': stress,
            'first_crack_token': v[4], 'surface_interaction_a': v[4] in ['aC','aS'], 'posthoc_source_mechanism': mechanism, 'source_fields': fields})
        nf = int(v[5]) if v[5].isdigit() else None
        if nf is None: assert v[5] == '>10000000'
        observed = [int(t) for t in v[6:11] if t.isdigit()]
        assert all(a < b for a,b in zip(observed,observed[1:])) and (nf is None or not observed or observed[-1]<nf)
        sizes = ['1/10','1/5','1/2','1','5/2']
        for pos, token in enumerate(v[6:11]):
            status = 'REPORTED_VALUE' if token.isdigit() else {'b':'FAILED_BEFORE_REACH','d':'MEASUREMENT_LOST','---':'NOT_REPORTED'}[token]
            n = int(token) if token.isdigit() else None
            fraction = None if n is None or nf is None else F(n,nf)
            reaches.append({'record_id': rid, 'surface_c_mm_exact': sizes[pos], 'status': status, 'source_token': token,
                'cycles_exact': None if n is None else str(n), 'fraction_of_reported_failure_life_exact': None if fraction is None else str(fraction),
                'cycles_from_reach_to_reported_failure_exact': None if fraction is None else str(nf-n)})
        for pos in range(4):
            tokens = v[6+pos:8+pos]
            if all(t.isdigit() for t in tokens): status = 'REPORTED_SURFACE_SECANT'; delta = int(tokens[1])-int(tokens[0])
            else: status = 'FAILED_BEFORE_REACH' if 'b' in tokens else 'MEASUREMENT_LOST' if 'd' in tokens else 'NOT_REPORTED'; delta = None
            rate = None if delta is None else (F(sizes[pos+1])-F(sizes[pos]))/delta
            spans.append({'record_id': rid, 'left_c_mm_exact': sizes[pos], 'right_c_mm_exact': sizes[pos+1], 'status': status,
                'delta_cycles_exact': None if delta is None else str(delta), 'surface_secant_mm_per_cycle_exact': None if rate is None else str(rate), 'posthoc_source_mechanism': mechanism})
            if rate is not None:
                assert rate.numerator*delta*(F(sizes[pos+1])-F(sizes[pos])).denominator == (F(sizes[pos+1])-F(sizes[pos])).numerator*rate.denominator
        if v[4] in ['C','aC'] and nf is not None and v[6].isdigit():
            frac = F(int(v[6]),nf); assert frac.numerator*nf == int(v[6])*frac.denominator
            corner.append({'record_id':rid,'R_exact':r,'fraction_exact':str(frac),'posthoc_source_mechanism':mechanism})
    summaries = []
    for r in ['1/2','0','-1/2','-1']:
        obs = sorted([F(x['fraction_exact']) for x in corner if x['R_exact']==r])
        summaries.append({'R_exact':r,'reported_rows':sum(x['R_exact']==r for x in rows),'corner_fraction_rows':len(obs),
            'minimum_fraction_exact':str(obs[0]),'maximum_fraction_exact':str(obs[-1]),'corner_rows_with_at_least_90_percent_at_0_1mm':sum(x>=F(9,10) for x in obs)})
    counts = {'source_rows':len(rows),'life_statuses':dict(Counter(x['source_fields']['Nf_cycles']['status'] for x in rows)),
        'posthoc_source_mechanisms':dict(Counter(x['posthoc_source_mechanism'] for x in rows)),'surface_interaction_a_rows':sum(x['surface_interaction_a'] for x in rows),
        'threshold_slots':len(reaches),'threshold_statuses':dict(Counter(x['status'] for x in reaches)),
        'adjacent_interval_slots':len(spans),'interval_statuses':dict(Counter(x['status'] for x in spans)),'corner_fraction_rows':len(corner)}
    return {'rows':rows,'thresholds':reaches,'intervals':spans,'corner_fractions':corner,'ratio_summaries':summaries,'counts':counts}


def verify(study, freeze):
    record.checked(freeze); expected = rebuild((record.HERE/'table-I.csv').read_bytes(), (record.HERE/'source/cycle-check.tsv').read_bytes())
    for k,v in expected.items(): assert study[k] == v, k
    assert study['status']=='PASS' and study['version']==record.VERSION and study['freeze_sha256']==freeze
    assert study['source_sha256']==record.sha(record.HERE/'source/NASA-TN-D-8224.pdf') and study['table_sha256']==record.sha(record.HERE/'table-I.csv')
    assert study['new_measurements']==0 and study['source_transcription_assessors']==1 and study['operating_authority']=='none'
    assert all(study[k] is False for k in ['untouched_holdout','physical_specimen_IDs_authenticated','native_predictor_training_or_scoring',
        'fatigue_law_or_growth_coefficient_fitted','dimensional_life_prediction','physical_uncertainty_bounds'])
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':freeze,'study_sha256':record.sha(record.HERE/'results/study.json'),
        'counts':expected['counts'],'primary_model_or_study_imported':False,'source_column_cells_reconstructed':602,
        'cycle_and_life_tokens_crosschecked_against_second_entry':258,'same_source_and_same_visual_assessor':True,
        'independent_physical_source_validation':False,'arithmetic':'Separate token/row reconstruction,integer cycle differences and exact cross-multiplied surface secants/life fractions. Source review and secondary entry share one assessor.'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True)
    p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args()
    source=record.HERE/'results/study.json';assert record.sha(source)==a.study_sha256
    obj=verify(record.load(source),a.freeze_sha256);target=record.HERE/'results/audit.json'
    if a.mode=='capture':record.write(target,obj)
    elif record.sha(target)!=a.audit_sha256 or target.read_bytes()!=record.encoded(obj):raise ValueError('exact audit replay')
    print({'status':'PASS','mode':a.mode,'sha256':record.sha(target),'counts':obj['counts']})
