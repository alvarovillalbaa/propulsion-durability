"""Independent Decimal110 block/event reconstruction; no primary numerical imports."""
import argparse
from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
from itertools import permutations, product
import sys
import time
import records


def need(value, reason):
    if not value:
        raise ValueError(reason)


def dec(value):
    q = Q(value); return D(q.numerator)/D(q.denominator)


def box(pair, value, protocol, counts, label, width_key='state_width_max_exact'):
    need(isinstance(pair, list) and len(pair) == 2 and all(type(x) is int for x in pair), label+' dyadic shape')
    lo, hi = [D(x)/D(2**protocol['interval_bits']) for x in pair]
    need(lo <= value <= hi and 0 <= hi-lo <= dec(protocol[width_key]), label+' enclosure/width')
    counts['dyadic_pairs'] += 1


def verify(report, protocol, inputs, freeze, study_sha):
    began = time.monotonic()
    expected = {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': freeze,
                'source_binding_sha256': records.sha(records.HERE/'source-binding.json'), 'interval_bits': 96, 'errors': [],
                'new_measurements': 0, 'new_untouched_empirical_holdout': False, 'physical_C_Kc_geometry_or_cycles_per_tau_identified': False,
                'physical_fatigue_damage': None, 'physical_remaining_life': None, 'qualified_fatigue_curve': None,
                'physical_validation': False, 'physical_overload_retardation_modeled': False,
                'parent_cycle_reduction_order_used_as_chronology': False, 'operating_authority': 'none'}
    need(set(report) == set(expected)|{'rows', 'groups', 'counts'}, 'complete report fields')
    for key, value in expected.items():
        need(type(report[key]) is type(value) and report[key] == value, 'report metadata: '+key)
    need(len(report['rows']) == protocol['cases'] == 504 and len(report['groups']) == protocol['groups'] == 84, 'complete matrix')
    blocks = {r['id']: Q(r['max_intensity_at_reference_crack_over_toughness_exact']) for r in inputs['blocks']}
    definitions = list(product(inputs['initial_crack_ratios_exact'], inputs['threshold_over_toughness_exact'], inputs['stress_ratios_R_exact'], inputs['exposure_cards']))
    counts = Counter(); outcomes = Counter(); endpoint_groups = event_groups = 0
    with localcontext() as context:
        context.prec = 110
        for index, (xs, es, rs, card) in enumerate(definitions):
            identity = {'group_index': index, 'initial_x_exact': xs, 'eta_exact': es, 'R_exact': rs, 'exposure_card': card['id']}
            durations = {k: Q(v) for k, v in card['normalized_duration_exact'].items()}; eta2 = dec(es)**2
            q2s = {k: ((1-Q(rs))*u)**2 for k, u in blocks.items()}; doses = {}; group_outcomes = Counter(); finals = {}
            for j, order in enumerate(permutations(blocks)):
                row = report['rows'][6*index+j]; key = ''.join(order)
                fixed = dict(identity, order=key, status='PASS', untruncated_continuation_is_attained_after_fracture=False)
                need(set(row) == set(fixed)|{'untruncated_blocks', 'untruncated_end_x_dyadic', 'untruncated_active_dose_exact', 'attained_blocks',
                                                 'outcome', 'first_event', 'attained_end_x_dyadic', 'attained_tau_dyadic'}, 'case fields')
                for name, value in fixed.items():
                    need(type(row[name]) is type(value) and row[name] == value, 'case identity/semantics: '+name)
                need(len(row['untruncated_blocks']) == len(row['attained_blocks']) == 3, 'all blocks retained')
                x = dec(xs); dose = Q(0)
                for item, block in zip(row['untruncated_blocks'], order, strict=True):
                    need(set(item) == {'block', 'threshold_active', 'start_x_dyadic', 'end_x_dyadic'} and item['block'] == block, 'untruncated block')
                    box(item['start_x_dyadic'], x, protocol, counts, 'untruncated start')
                    on = dec(q2s[block])*x >= eta2
                    need(item['threshold_active'] is on, 'independent untruncated threshold branch')
                    if on:
                        x *= (dec(q2s[block])*dec(durations[block])).exp(); dose += q2s[block]*durations[block]
                    box(item['end_x_dyadic'], x, protocol, counts, 'untruncated end'); counts['untruncated_blocks'] += 1
                box(row['untruncated_end_x_dyadic'], x, protocol, counts, 'untruncated final')
                need(Q(row['untruncated_active_dose_exact']) == dose, 'exact active growth dose'); doses[key] = dose; finals[key] = x
                if Q(es) == 0:
                    analytic = dec(xs)*sum((dec(q2s[k])*dec(durations[k]) for k in blocks), D(0)).exp()
                    box(row['untruncated_end_x_dyadic'], analytic, protocol, counts, 'zero-threshold analytic composition')
                    counts['zero_threshold_analytic_endpoints'] += 1
                x = dec(xs); elapsed = D(0); event = None
                for item, block in zip(row['attained_blocks'], order, strict=True):
                    fields = {'block', 'status', 'threshold_active', 'start_x_dyadic', 'end_x_dyadic', 'consumed_tau_dyadic'}
                    need(set(item) == fields and item['block'] == block, 'attained block fields')
                    if event is not None:
                        need(item == {'block': block, 'status': 'UNEXECUTED', 'threshold_active': None, 'start_x_dyadic': None,
                                      'end_x_dyadic': None, 'consumed_tau_dyadic': None}, 'post-fracture exposure must stay unexecuted')
                        counts['unexecuted_blocks'] += 1; continue
                    box(item['start_x_dyadic'], x, protocol, counts, 'attained start')
                    u2 = dec(blocks[block]**2); q2 = dec(q2s[block]); critical = D(1)/u2; duration = dec(durations[block])
                    if u2*x >= 1:
                        status, consumed, on = 'FRACTURE_AT_ENTRY', D(0), None
                    else:
                        on = q2*x >= eta2; candidate = x*(q2*duration).exp() if on else x
                        if u2*candidate < 1:
                            status, consumed, x = 'COMPLETED', duration, candidate
                        else:
                            need(on, 'inactive crack cannot cross fixed barrier')
                            status = 'FRACTURE_DURING_BLOCK'; consumed = (critical/x).ln()/q2; x = critical
                            need(0 <= consumed <= duration, 'independent crossing inside block')
                    elapsed += consumed
                    need(item['status'] == status and item['threshold_active'] is on, 'attained status/threshold')
                    box(item['end_x_dyadic'], x, protocol, counts, 'attained end')
                    box(item['consumed_tau_dyadic'], consumed, protocol, counts, 'consumed normalized exposure', 'event_time_width_max_exact')
                    counts['attained_executed_blocks'] += 1
                    if status != 'COMPLETED':
                        ev = row['first_event']; need(set(ev) == {'type', 'block', 'global_tau_dyadic', 'local_tau_dyadic'}, 'event fields')
                        need(ev['type'] == status and ev['block'] == block, 'event type and loading step')
                        box(ev['global_tau_dyadic'], elapsed, protocol, counts, 'first event global time', 'event_time_width_max_exact')
                        box(ev['local_tau_dyadic'], consumed, protocol, counts, 'first event local time', 'event_time_width_max_exact')
                        event = status; counts['fracture_entry_events' if status == 'FRACTURE_AT_ENTRY' else 'fracture_during_events'] += 1
                expected_outcome = 'NO_EVENT_BY_END' if event is None else event
                need(row['outcome'] == expected_outcome and (row['first_event'] is None) == (event is None), 'model event-free end is not failure')
                box(row['attained_end_x_dyadic'], x, protocol, counts, 'attained final crack')
                box(row['attained_tau_dyadic'], elapsed, protocol, counts, 'attained final exposure', 'event_time_width_max_exact')
                group_outcomes[expected_outcome] += 1; outcomes[expected_outcome] += 1; counts['cases'] += 1
            need(min(doses.values()) == doses['LMH'] and max(doses.values()) == doses['HML'], 'exact sorted dose extrema')
            need(abs(min(finals.values())-finals['LMH']) < D('1e-95') and abs(max(finals.values())-finals['HML']) < D('1e-95'), 'independent sorted endpoint extrema')
            for value in doses.values():
                need(doses['LMH'] <= value <= doses['HML'], 'each exact dose inside sorting envelope'); counts['sorting_dose_predicates'] += 1
            if Q(es) == 0:
                need(len(set(doses.values())) == 1, 'zero-threshold dose commutation'); counts['zero_threshold_groups'] += 1
            endpoint = len(set(doses.values())) > 1; presence = 'NO_EVENT_BY_END' in group_outcomes and len(group_outcomes) > 1
            group = dict(identity, status='PASS', untruncated_endpoint_order_dependent=endpoint,
                         active_doses_exact={k: str(v) for k, v in doses.items()}, outcomes=dict(group_outcomes), event_presence_order_dependent=presence,
                         planned_histogram={k: {'u_exact': str(blocks[k]), 'duration_tau_exact': str(durations[k])} for k in blocks})
            need(report['groups'][index] == group, 'complete matched-histogram group summary')
            endpoint_groups += endpoint; event_groups += presence; counts['matched_histogram_groups'] += 1
            need(time.monotonic()-began <= protocol['phase_wall_seconds'], '300s independent phase cap')
    need(report['counts'] == {'cases': 504, 'groups': 84, 'outcomes': dict(outcomes), 'untruncated_endpoint_order_dependent_groups': endpoint_groups,
                              'event_presence_order_dependent_groups': event_groups}, 'complete counts')
    return {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': freeze, 'study_sha256': study_sha,
            'counts': dict(counts), 'outcomes': dict(outcomes), 'untruncated_endpoint_order_dependent_groups': endpoint_groups,
            'event_presence_order_dependent_groups': event_groups, 'primary_growth_or_interval_modules_imported': False,
            'shared_written_model_and_authored_inputs': True, 'formal_proof_assistant': False,
            'physical_validation': False, 'physical_remaining_life': None, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256', required=True); parser.add_argument('--audit-sha256')
    args = parser.parse_args(); protocol = records.checked(args.freeze_sha256); path = records.HERE/'results/audit.json'; study = records.HERE/'results/study.json'
    need(records.sha(study) == args.study_sha256, 'external study binding')
    need(args.mode != 'capture' or not path.exists(), 'preserve first audit')
    if args.mode == 'replay':
        need(records.sha(path) == args.audit_sha256, 'external audit binding')
    result = verify(records.load(study), protocol, records.load(records.HERE/'inputs.json'), args.freeze_sha256, args.study_sha256)
    need(not {'kernel', 'bounds', 'study'}.intersection(sys.modules), 'primary numerical import')
    if args.mode == 'capture':
        records.write(path, result)
    else:
        need(records.encoded(result) == path.read_bytes(), 'byte-exact audit replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': records.sha(path)})


if __name__ == '__main__':
    main()
