"""Capture and replay the frozen exact open-gap matrix without optimization."""
import argparse
from fractions import Fraction as F
import time
import record
import kernel

def run(p):
    began = time.monotonic()
    parent = record.parent()
    manifest, blocks, ledger = record.sources()
    assert record.pack(manifest) == parent['source_manifest'] and ledger == parent['slot_ledger']
    cases = []
    for old in parent['cases']:
        cases.append(kernel.run_case(old, blocks, p['epsilons']))
        assert time.monotonic()-began < p['phase_wall_seconds']
    profiles = [q for c in cases for q in c['profiles']]
    counts = {'cases': len(cases), 'source_rows': 16777, 'source_numeric_cells': 100662,
              'observed_blocks': 46, 'planned_slots': 52, 'absent_slots': 6,
              'profiles': len(profiles), 'strict_profiles': sum(q['strictly_interior'] for q in profiles),
              'source_point_checks': sum(q['witness']['source_point_checks'] for q in profiles),
              'bridge_roles': sum(len(q['witness']['bridges']) for q in profiles),
              'block_roles': sum(len(q['witness']['blocks']) for q in profiles),
              'nonattainment_certificates': len(cases), 'equal_infima': len(cases)}
    assert (counts['source_point_checks'], counts['bridge_roles'], counts['block_roles']) == (352317, 924, 966)
    return {'status': 'PASS', 'version': record.VERSION, 'parent_pins': record.PINS,
            'source_manifest': manifest, 'slot_ledger': ledger, 'cases': cases, 'counts': counts,
            'screens': [{'case_id': c['case_id'], 'allowance_mm': cap, 'compatible': F(cap) > c['infimum_mm']}
                        for c in cases for cap in p['screens_mm']],
            'density_theorem': {'all_positive_epsilon': True, 'open_infimum_equals_closed': True,
                                'delta_rule': 'epsilon=min(1/2,delta/(Es-E*)) when Es>E*; strict seed otherwise'},
            'new_floating_optimization': False, 'old_optimization_replayed': False,
            **{k: p[k] for k in ['limits', 'timing_class', 'unit_roles']}}

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    d = run(p)
    target = record.HERE/'results/study.json'
    if args.mode == 'capture':
        record.write(target, d)
    else:
        assert record.sha(target) == args.study_sha256 and record.load(target) == record.pack(d)
    print(record.encoded({'status': 'PASS', 'mode': args.mode, 'study_sha256': record.sha(target), 'counts': d['counts']}).decode(), end='')
