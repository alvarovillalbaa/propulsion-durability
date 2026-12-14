"""Postcapture planned/attained exposure tables; no material or life fitting."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]; OUT = OWNER/'docs/results/2026/11-19'; STAGE = OWNER/'successors/crack-sequence-v1'
sys.path.insert(0, str(STAGE)); import records
FREEZE = '6e05f89cb54a451705d496c9b8b923de98a4b72a4f9d1a65f135bcec4a9d1935'
STUDY = '485805d8a2dc150d38c67c2efffb66c48c1ffb8fd0817aa57f74ad65759f3134'
AUDIT = 'c956ef8c2585a3cf6a9655beab4ae26c83b86b11fe3f3d6ea6754f5dd60a9ec6'


def csv_bytes(rows):
    stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode()


def exact_pair(pair):
    return ['', ''] if pair is None else [str(Q(x, 2**96)) for x in pair]


def interval(row, label, pair):
    a, b = exact_pair(pair); row[label+'_lower_exact'] = a; row[label+'_upper_exact'] = b


def outward(pair):
    lo, hi = map(Q, exact_pair(pair)); scale = 10**6
    a = lo.numerator*scale//lo.denominator; b = -((-hi.numerator*scale)//hi.denominator)
    def display(v):
        sign = '-' if v < 0 else ''; v = abs(v)
        return sign+str(v//scale)+'.'+str(v % scale).zfill(6)
    return [display(a), display(b)]


def analyze():
    records.checked(FREEZE); assert records.sha(STAGE/'results/study.json') == STUDY and records.sha(STAGE/'results/audit.json') == AUDIT
    study = records.load(STAGE/'results/study.json'); audit = records.load(STAGE/'results/audit.json')
    assert study['status'] == audit['status'] == 'PASS' and audit['study_sha256'] == STUDY
    cases = []; blocks = []; groups = []; summary = []
    for raw in study['rows']:
        identity = {k: raw[k] for k in ('group_index', 'initial_x_exact', 'eta_exact', 'R_exact', 'exposure_card', 'order')}
        ev = raw['first_event']; row = dict(identity, outcome=raw['outcome'], first_event_block='' if ev is None else ev['block'],
                    untruncated_active_dose_exact=raw['untruncated_active_dose_exact'])
        for label, values in [('counterfactual_untruncated_end_x', raw['untruncated_end_x_dyadic']), ('attained_end_x', raw['attained_end_x_dyadic']),
                              ('attained_tau', raw['attained_tau_dyadic']), ('first_event_global_tau', None if ev is None else ev['global_tau_dyadic'])]:
            interval(row, label, values)
        cases.append(row)
        for item in raw['attained_blocks']:
            row = dict(identity, block=item['block'], status=item['status'], threshold_active='' if item['threshold_active'] is None else item['threshold_active'])
            for label, key in [('attained_start_x', 'start_x_dyadic'), ('attained_end_x', 'end_x_dyadic'), ('consumed_tau', 'consumed_tau_dyadic')]:
                interval(row, label, item[key])
            blocks.append(row)
    for raw in study['groups']:
        groups.append({**{k: raw[k] for k in ('group_index', 'initial_x_exact', 'eta_exact', 'R_exact', 'exposure_card')},
                       'untruncated_endpoint_order_dependent': raw['untruncated_endpoint_order_dependent'],
                       'event_presence_order_dependent': raw['event_presence_order_dependent'],
                       'ascending_active_dose_exact': raw['active_doses_exact']['LMH'], 'descending_active_dose_exact': raw['active_doses_exact']['HML'],
                       **{k: raw['outcomes'].get(k, 0) for k in ('NO_EVENT_BY_END', 'FRACTURE_AT_ENTRY', 'FRACTURE_DURING_BLOCK')}})
    for eta in records.load(STAGE/'inputs.json')['threshold_over_toughness_exact']:
        for R in ('0', '1/2'):
            for card in ('equal', 'matched_dose'):
                chosen = [r for r in groups if (r['eta_exact'], r['R_exact'], r['exposure_card']) == (eta, R, card)]
                summary.append({'eta_exact': eta, 'R_exact': R, 'exposure_card': card, 'groups': len(chosen),
                                **{key: sum(r[key] for r in chosen) for key in ('NO_EVENT_BY_END', 'FRACTURE_AT_ENTRY', 'FRACTURE_DURING_BLOCK',
                                    'untruncated_endpoint_order_dependent', 'event_presence_order_dependent')}})
    def example(x, eta, order):
        r = next(r for r in study['rows'] if (r['initial_x_exact'], r['eta_exact'], r['R_exact'], r['exposure_card'], r['order']) == (x, eta, '0', 'equal', order))
        return {'initial_x_exact': x, 'eta_exact': eta, 'R_exact': '0', 'exposure_card': 'equal', 'order': order, 'outcome': r['outcome'],
                'active_dose_exact': r['untruncated_active_dose_exact'], 'counterfactual_untruncated_x_outward': outward(r['untruncated_end_x_dyadic']),
                'attained_end_x_outward': outward(r['attained_end_x_dyadic']), 'attained_tau_outward': outward(r['attained_tau_dyadic']),
                'first_event_block': None if r['first_event'] is None else r['first_event']['block']}
    examples = {'ungated_first_passage': [example('1', '0', order) for order in ('LMH', 'HML')],
                'threshold_endpoint': [example('1/2', '1/4', order) for order in ('LMH', 'HML')]}
    tables = {'crack-sequence-cases.csv': cases, 'crack-sequence-attained-blocks.csv': blocks, 'crack-sequence-groups.csv': groups, 'crack-sequence-summary.csv': summary}
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    analysis = {'version': records.VERSION, 'status': 'PASS', 'pins': {'freeze': FREEZE, 'study': STUDY, 'audit': AUDIT},
                'counts': study['counts'], 'independent_counts': audit['counts'], 'display': summary,
                'unexecuted_block_rows': sum(r['status'] == 'UNEXECUTED' for r in blocks), 'postcapture_examples': examples,
                'CSV': {name: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(tables[name])} for name, raw in payloads.items()},
                'matched_histograms_are_planned_not_necessarily_attained': True,
                'untruncated_growth_after_fracture_is_counterfactual': True, 'no_event_by_end_is_not_failure': True,
                'new_measurements': 0, 'physical_remaining_life': None, 'physical_fatigue_damage': None,
                'physical_C_Kc_geometry_or_cycles_per_tau_identified': False, 'physical_overload_retardation_modeled': False,
                'physical_validation': False, 'operating_authority': 'none'}
    return analysis, tables, payloads


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    analysis, tables, payloads = analyze(); payloads['crack-sequence-analysis.json'] = records.encoded(analysis)
    for name, raw in payloads.items():
        assert len(raw) <= 4194304
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print({'status': 'PASS', 'CSV_rows': sum(map(len, tables.values())), 'CSV_cells': sum(len(r) for rows in tables.values() for r in rows), 'summary': analysis['display'], 'examples': analysis['postcapture_examples']})


if __name__ == '__main__':
    main()
