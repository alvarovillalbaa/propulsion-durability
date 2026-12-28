"""Complete public-coordinate matrix and prefix isolation; exclusive capture/replay."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import hashlib
import time
import block_records as record
import block_model as model
from block_totals import Aggregate, row_result, SCALE


def execute(pin, protocol, progress):
    assert protocol['score_grid_denominator'] == SCALE
    intake, manifests = record.manifests()
    groups, tapes, counts = [], [], Counter()
    began = time.monotonic()
    for item in manifests:
        path = record.HERE/'source'/item['local']
        rows = model.parse(path.read_bytes())
        proof = model.calculate(rows, protocol['window_cycles'], protocol['future_horizon_cycles'])
        isolated = model.isolation(rows, proof, protocol['window_cycles'])
        total, parts, fingerprint, numeric = Aggregate(), [], hashlib.sha256(), hashlib.sha256()
        for first, end in model.blocks(rows):
            block = Aggregate()
            G = rows[first][1]
            assert all(row[1] == G for row in rows[first:end]), 'registered recorded G constant within block'
            for i in range(first, end):
                progress.update(record=item['local'], row=i, block=rows[i][2])
                values = row_result(rows, i, proof[i], first, end, protocol)
                total.push(values)
                block.push(values)
                fingerprint.update(record.encoded(model.observation(rows[i])))
                N, normalized_G, source_block, y, rate, ratio = rows[i]
                numeric.update(record.encoded([N, normalized_G, source_block, Q(y, 10000), rate, ratio]))
                counts['source_rows'] += 1
                counts['scheduled_arm_rows'] += 4
            parts.append({'block_id': rows[first][2], 'first_row': first, 'last_row': end-1,
                'first_N': rows[first][0], 'last_N': rows[end-1][0], 'reported_Gmax_Gc': G, **block.result()})
            counts['source_blocks'] += 1
        counts['registered_prefix_cutoffs'] += len(isolated)
        counts['prefix_mutation_invariances'] += sum(x[3] for x in isolated)
        counts['centred_future_dependence_controls'] += sum(x[5] is True for x in isolated)
        counts['centred_no_future_controls'] += sum(x[5] is None for x in isolated)
        tapes.append({'record_id': item['local'], 'rows': proof, 'isolation': isolated})
        groups.append({'record_id': item['local'], 'raw_sha256': record.sha(path),
            'causal_observation_sha256': fingerprint.hexdigest(), 'source_numeric_sha256': numeric.hexdigest(),
            'source_rows': len(rows), 'blocks': parts, 'total': total.result()})
        assert time.monotonic()-began < protocol['phase_wall_seconds'], 'primary phase cap'
        print({'record': item['local'], 'rows': len(rows), 'blocks': len(parts)}, flush=True)
    raw = record.encoded(tapes)
    assert counts['source_rows'] == 16777 and counts['source_blocks'] == 46 and len(raw) <= protocol['maximum_tape_bytes']
    return {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': pin,
        'source_binding_sha256': record.sha(record.HERE/'source-binding.json'), 'acquisition_sha256': record.sha(record.HERE/'source/acquisition.json'),
        'records': groups, 'counts': dict(counts), 'tape_sha256': record.digest(raw), 'tape_bytes': len(raw),
        'units': {'cycles': 'cycle', 'coordinate': 'mm', 'growth_rate': 'mm/cycle', 'normalized_G': '1', 'squared_error': 'mm2'},
        'limits': protocol['limits'], 'new_physical_measurements': 0, 'protected_holdout': False,
        'physical_material_law_identified': False, 'native_predictor_admitted': False, 'operating_authority': 'none'}, raw


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256')
    args = parser.parse_args()
    protocol = record.checked(args.freeze_sha256)
    target, tape, progress = record.HERE/'results/study.json', record.HERE/'results/tape.json.gz', {}
    try:
        if args.mode == 'replay':
            assert record.sha(target) == args.study_sha256
        result, raw = execute(args.freeze_sha256, protocol, progress)
        record.checked(args.freeze_sha256)
        if args.mode == 'capture':
            record.compressed(tape, raw)
            record.write(target, result)
        else:
            assert target.read_bytes() == record.encoded(result) and record.uncompressed(tape)[0] == raw, 'exact logical primary replay'
        print({'status': 'PASS', 'sha256': record.sha(target), 'counts': result['counts']})
    except Exception as error:
        failure = record.HERE/('results/first-failure-primary-'+args.mode+'.json')
        if not failure.exists():
            record.write(failure, {'status': 'FAIL', 'type': type(error).__name__, 'reason': str(error), 'progress': progress})
        raise


if __name__ == '__main__':
    main()
