"""Typed source missingness, life fractions and surface-coordinate secants."""
from collections import Counter
import csv
from decimal import Decimal
from fractions import Fraction as Q
import io
import re

HEADER = ['pdf_page', 'row_on_page', 'R', 'Smax_MPa', 'first_crack', 'Nf_cycles', 'N_at_0.1mm', 'N_at_0.2mm', 'N_at_0.5mm', 'N_at_1.0mm', 'N_at_2.5mm', 'linear_extent_mm', 'B_per_cycle', 'penetration_c_mm']
LENGTHS = ['1/10', '1/5', '1/2', '1', '5/2']
NUMBER = re.compile(r'(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:e-[0-9]+)?\Z')


def cell(token, field):
    if token in ['---', 'b', 'd']:
        status = {'---': 'NOT_REPORTED', 'b': 'FAILED_BEFORE_REACH', 'd': 'MEASUREMENT_LOST'}[token]
        if token == 'b' and not field.startswith('N_at_'): raise ValueError('fracture marker outside threshold')
        return {'token': token, 'status': status, 'value_exact': None, 'not_typical_corner_annotation': False}
    marked = token.startswith('c'); body = token[1:] if marked else token
    greater = body.startswith('>'); body = body[1:] if greater else body
    if not NUMBER.fullmatch(body): raise ValueError('source number grammar')
    value = Q(Decimal(body))
    if value <= 0: raise ValueError('positive source quantity')
    if field.startswith('N') and value.denominator != 1: raise ValueError('integer cycles')
    if greater and field not in ['Nf_cycles', 'linear_extent_mm']: raise ValueError('unsupported lower-bound column')
    if marked and field not in ['linear_extent_mm', 'penetration_c_mm']: raise ValueError('misplaced c annotation')
    return {'token': token, 'status': 'REPORTED_LOWER_BOUND' if greater else 'REPORTED_VALUE', 'value_exact': str(value), 'not_typical_corner_annotation': marked}


def parse(raw):
    f = csv.DictReader(io.StringIO(raw.decode('ascii')))
    if f.fieldnames != HEADER: raise ValueError('complete source columns')
    rows = []
    for fields in f:
        if set(fields) != set(HEADER) or any(v is None for v in fields.values()): raise ValueError('row width')
        page, idx = int(fields['pdf_page']), int(fields['row_on_page'])
        if page not in [20, 21] or idx < 1: raise ValueError('source locator')
        ratio = Q(fields['R']); stress = Q(fields['Smax_MPa']); crack = fields['first_crack']
        if ratio not in [Q(1, 2), 0, Q(-1, 2), -1] or stress <= 0 or crack not in ['C', 'aC', 'S', 'aS', '---']: raise ValueError('source regime')
        vals = {k: cell(fields[k], k) for k in HEADER[5:]}
        life = vals['Nf_cycles']; observed = [Q(vals[k]['value_exact']) for k in HEADER[6:11] if vals[k]['status'] == 'REPORTED_VALUE']
        if observed != sorted(set(observed)): raise ValueError('strictly increasing observed crack cycles')
        if life['status'] == 'REPORTED_VALUE' and observed and observed[-1] >= Q(life['value_exact']): raise ValueError('reach before complete failure')
        if any(v['status'] == 'FAILED_BEFORE_REACH' for v in vals.values()) and life['status'] != 'REPORTED_VALUE': raise ValueError('fracture marker needs failure')
        mechanism = 'CORNER_WITH_A_FLAG' if crack == 'aC' else 'CORNER_NO_A_FLAG' if crack == 'C' else 'SURFACE_FIRST' if crack.endswith('S') else 'NOT_REPORTED'
        rows.append({'record_id': 'NASA-TN-D-8224:tableI:p'+str(page)+':row'+str(idx), 'pdf_page': page, 'row_on_page': idx,
            'R_exact': str(ratio), 'Smax_MPa_exact': str(stress), 'first_crack_token': crack, 'surface_interaction_a': crack.startswith('a'),
            'posthoc_source_mechanism': mechanism, 'source_fields': vals})
    if len(rows) != 43 or [(r['pdf_page'], r['row_on_page']) for r in rows] != [(p, i) for p, n in [(20, 22), (21, 21)] for i in range(1, n+1)]: raise ValueError('complete Table I inventory')
    return rows


def build(rows):
    thresholds = []; intervals = []; fractions = []
    for row in rows:
        rid = row['record_id']; life = row['source_fields']['Nf_cycles']; nf = Q(life['value_exact']) if life['status'] == 'REPORTED_VALUE' else None
        reaches = [row['source_fields'][k] for k in HEADER[6:11]]
        for length, reach in zip(LENGTHS, reaches, strict=True):
            cycle = Q(reach['value_exact']) if reach['status'] == 'REPORTED_VALUE' else None
            frac = None if nf is None or cycle is None else cycle/nf
            thresholds.append({'record_id': rid, 'surface_c_mm_exact': length, 'status': reach['status'], 'source_token': reach['token'],
                'cycles_exact': None if cycle is None else str(cycle), 'fraction_of_reported_failure_life_exact': None if frac is None else str(frac),
                'cycles_from_reach_to_reported_failure_exact': None if frac is None else str(nf-cycle)})
        for i, (left, right) in enumerate(zip(reaches, reaches[1:])):
            statuses = [left['status'], right['status']]
            status = 'REPORTED_SURFACE_SECANT' if statuses == ['REPORTED_VALUE']*2 else 'FAILED_BEFORE_REACH' if 'FAILED_BEFORE_REACH' in statuses else 'MEASUREMENT_LOST' if 'MEASUREMENT_LOST' in statuses else 'NOT_REPORTED'
            delta = Q(right['value_exact'])-Q(left['value_exact']) if status == 'REPORTED_SURFACE_SECANT' else None
            rate = (Q(LENGTHS[i+1])-Q(LENGTHS[i]))/delta if delta is not None else None
            intervals.append({'record_id': rid, 'left_c_mm_exact': LENGTHS[i], 'right_c_mm_exact': LENGTHS[i+1], 'status': status,
                'delta_cycles_exact': None if delta is None else str(delta), 'surface_secant_mm_per_cycle_exact': None if rate is None else str(rate),
                'posthoc_source_mechanism': row['posthoc_source_mechanism']})
        first = reaches[0]
        if row['first_crack_token'].endswith('C') and nf is not None and first['status'] == 'REPORTED_VALUE':
            fractions.append({'record_id': rid, 'R_exact': row['R_exact'], 'fraction_exact': str(Q(first['value_exact'])/nf), 'posthoc_source_mechanism': row['posthoc_source_mechanism']})
    summaries = []
    for ratio in ['1/2', '0', '-1/2', '-1']:
        selected = [x for x in fractions if x['R_exact'] == ratio]
        summaries.append({'R_exact': ratio, 'reported_rows': sum(r['R_exact'] == ratio for r in rows), 'corner_fraction_rows': len(selected),
            'minimum_fraction_exact': str(min(Q(x['fraction_exact']) for x in selected)), 'maximum_fraction_exact': str(max(Q(x['fraction_exact']) for x in selected)),
            'corner_rows_with_at_least_90_percent_at_0_1mm': sum(Q(x['fraction_exact']) >= Q(9, 10) for x in selected)})
    counts = {'source_rows': len(rows), 'life_statuses': dict(Counter(r['source_fields']['Nf_cycles']['status'] for r in rows)),
        'posthoc_source_mechanisms': dict(Counter(r['posthoc_source_mechanism'] for r in rows)), 'surface_interaction_a_rows': sum(r['surface_interaction_a'] for r in rows),
        'threshold_slots': len(thresholds), 'threshold_statuses': dict(Counter(x['status'] for x in thresholds)),
        'adjacent_interval_slots': len(intervals), 'interval_statuses': dict(Counter(x['status'] for x in intervals)), 'corner_fraction_rows': len(fractions)}
    return {'rows': rows, 'thresholds': thresholds, 'intervals': intervals, 'corner_fractions': fractions, 'ratio_summaries': summaries, 'counts': counts}
