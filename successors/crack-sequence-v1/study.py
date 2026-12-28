"""Exclusive complete planned-histogram permutation capture and exact replay."""
import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import permutations, product
import time
import records
import bounds
import kernel


def run(inputs, protocol, freeze):
    began = time.monotonic(); rows = []; groups = []; errors = []
    blocks = {r['id']: Q(r['max_intensity_at_reference_crack_over_toughness_exact']) for r in inputs['blocks']}
    for index, (xs, es, rs, card) in enumerate(product(inputs['initial_crack_ratios_exact'], inputs['threshold_over_toughness_exact'],
                                                       inputs['stress_ratios_R_exact'], inputs['exposure_cards'])):
        selected = []; durations = {k: Q(v) for k, v in card['normalized_duration_exact'].items()}
        identity = {'group_index': index, 'initial_x_exact': xs, 'eta_exact': es, 'R_exact': rs, 'exposure_card': card['id']}
        for order in permutations(blocks):
            try:
                result = kernel.path(Q(xs), Q(es), Q(rs), order, blocks, durations, protocol)
                row = dict(identity, order=''.join(order), status='PASS', **result)
            except ValueError as exc:
                row = dict(identity, order=''.join(order), status='NUMERICAL_INDETERMINATE', reason=str(exc)); errors.append(row)
            rows.append(row); selected.append(row)
        if all(r['status'] == 'PASS' for r in selected):
            doses = {r['order']: Q(r['untruncated_active_dose_exact']) for r in selected}
            if min(doses.values()) != doses['LMH'] or max(doses.values()) != doses['HML']:
                raise ValueError('prederived ascending/descending dose extrema')
            if Q(es) == 0 and len(set(doses.values())) != 1:
                raise ValueError('zero-threshold commutation control')
            outcomes = Counter(r['outcome'] for r in selected)
            groups.append(dict(identity, status='PASS', untruncated_endpoint_order_dependent=len(set(doses.values())) > 1,
                          active_doses_exact={k: str(v) for k, v in doses.items()}, outcomes=dict(outcomes),
                          event_presence_order_dependent='NO_EVENT_BY_END' in outcomes and len(outcomes) > 1,
                          planned_histogram={k: {'u_exact': str(blocks[k]), 'duration_tau_exact': str(durations[k])} for k in blocks}))
        else:
            groups.append(dict(identity, status='NUMERICAL_INDETERMINATE'))
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('300s primary phase cap')
    return {'version': records.VERSION, 'status': 'PASS' if not errors else 'FAIL', 'freeze_sha256': freeze,
            'source_binding_sha256': records.sha(records.HERE/'source-binding.json'), 'interval_bits': bounds.BITS,
            'rows': rows, 'groups': groups, 'errors': errors, 'counts': {'cases': len(rows), 'groups': len(groups),
              'outcomes': dict(Counter(r['outcome'] for r in rows if r['status'] == 'PASS')),
              'untruncated_endpoint_order_dependent_groups': sum(g.get('untruncated_endpoint_order_dependent', False) for g in groups),
              'event_presence_order_dependent_groups': sum(g.get('event_presence_order_dependent', False) for g in groups)},
            'new_measurements': 0, 'new_untouched_empirical_holdout': False, 'physical_C_Kc_geometry_or_cycles_per_tau_identified': False,
            'physical_fatigue_damage': None, 'physical_remaining_life': None, 'qualified_fatigue_curve': None,
            'physical_validation': False, 'physical_overload_retardation_modeled': False,
            'parent_cycle_reduction_order_used_as_chronology': False, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256'); args = parser.parse_args()
    protocol = records.checked(args.freeze_sha256); path = records.HERE/'results/study.json'
    if args.mode == 'capture' and path.exists():
        raise ValueError('preserve first capture')
    if args.mode == 'replay' and records.sha(path) != args.study_sha256:
        raise ValueError('external study mismatch')
    result = run(records.load(records.HERE/'inputs.json'), protocol, args.freeze_sha256); records.checked(args.freeze_sha256)
    if args.mode == 'capture':
        records.write(path, result)
    elif records.encoded(result) != path.read_bytes():
        raise ValueError('byte-exact study replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': records.sha(path)})
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
