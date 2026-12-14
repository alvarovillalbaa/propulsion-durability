"""Separate text parser, block-extrema clock boxes and suffix order proof."""
import argparse
import csv
from fractions import Fraction as F
import json
import re
import record


def parse(raw):
    lines = raw.decode('ascii').splitlines()
    assert len(lines[0].split(';')) == 7, 'header'
    answer, seen, current = [], set(), None
    for line in lines[1:]:
        if not line.strip():
            continue
        tokens = line.split()
        assert len(tokens) == 6 and all(re.fullmatch(r'[+-]?\d+(?:\.\d+)?', x) for x in tokens), 'six decimal cells'
        row = tuple(F(x) for x in tokens)
        assert row[0].denominator == row[2].denominator == 1 and row[2] > 0, 'integer axes'
        n, b = int(row[0]), int(row[2])
        assert not answer or n > answer[-1][0], 'strict cycle order'
        if b != current:
            assert b not in seen, 'noncontiguous block'
            seen.add(b)
            current = b
        answer.append((n, row[1], b, *row[3:]))
    assert answer, 'empty source'
    return answer


def plans():
    with (record.HERE / 'schedule-second.tsv').open(newline='') as f:
        t = list(csv.DictReader(f, delimiter='\t'))
    a = [(int(r['block']), F(r['Gmax_over_Gc']), F(r['Mmax_Nm']), int(r['cycles'])) for r in t]
    b = record.load(record.HERE / 'schedule.json')
    assert a == [(x, F(y), F(z), w) for x, y, z, w in b['rows']], 'two typed schedules'
    assert [r[0] for r in a] == list(range(1, 27)) and sum(r[3] for r in a) == b['printed_total_cycles'] == 110150
    return a


def suffix_floor(values):
    suffix, distance = values[-1], F(0)
    for y in reversed(values):
        distance = max(distance, y - suffix)
        suffix = min(suffix, y)
    return distance / 2


def recover(values, e):
    lower, upper, out = None, None, []
    for y in values:
        lower = y - e if lower is None else max(lower, y - e)
        upper = y + e
        assert lower <= upper, 'empty forward reachable set'
        out.append(str(lower))
    return out


def verify(d):
    assert set(d) == {'version', 'methods_sha256', 'schedule_sha256', 'source_rows', 'source_numeric_cells',
        'energy_ratio_exact', 'records', 'source_assessors', 'physical_validation', 'native_admission',
        'resolution_is_error_bound', 'specimen_failure_labels_created'}, 'report shape'
    assert d['version'] == record.VERSION and d['source_rows'] == 16777 and d['source_numeric_cells'] == 100662, 'cohort'
    assert d['source_assessors'] == 1 and d['physical_validation'] is False and d['native_admission'] is False
    assert d['resolution_is_error_bound'] is False and d['specimen_failure_labels_created'] == 0, 'evidence boundary'
    assert d['methods_sha256'] == record.sha(record.HERE / 'methods.json') and d['schedule_sha256'] == record.sha(record.HERE / 'schedule.json')
    methods = record.load(record.HERE / 'methods.json')
    assert F(methods['moment_ratio_R']) ** 2 == F(d['energy_ratio_exact']) == F(1, 25), 'moment versus energy ratio'
    assert methods['resolution_is_calibrated_error_bound'] is False and F(methods['coordinate_resolution_mm']) == F(1, 20)
    plan = plans()
    assert len(d['records']) == 2
    counts = {'source_rows': 0, 'source_numeric_cells': 0, 'plan_slots': 0, 'observed_blocks': 0,
        'absent_blocks': 0, 'gamma_mismatch_rows': 0, 'zero_offset_outside_rows': 0,
        'off_nominal_grid_rows': 0, 'missing_nominal_grid_points': 0, 'scopes': 0, 'screen_roles': 0,
        'screen_feasible': 0, 'path_coordinates': 0, 'transitions': 0}
    record_summaries = []
    for expected_name, r in zip(['ExpDataT11B05DEM01.txt', 'ExpDataT12B02DEM02.txt'], d['records'], strict=True):
        assert r['record'] == expected_name
        path = record.OWNER / 'successors/delamination-block-v1/source' / expected_name
        rows = parse(path.read_bytes())
        assert r['source_sha256'] == record.sha(path) and r['numeric_sha256'] == record.numeric_digest(rows), 'all source cells'
        assert r['rows'] == len(rows) and (r['first_N'], r['last_N']) == (rows[0][0], rows[-1][0])
        counts['source_rows'] += len(rows)
        counts['source_numeric_cells'] += 6 * len(rows)
        assert len(r['slots']) == 26
        low, high, start, scopes = [], [], 0, [(expected_name + ':whole', rows)]
        for (block, gamma, moment, duration), slot in zip(plan, r['slots'], strict=True):
            end = start + duration
            group = [x for x in rows if x[2] == block]
            assert slot['record'] == expected_name and slot['block'] == block
            assert (slot['planned_start_exclusive'], slot['planned_end_inclusive'], slot['planned_cycles']) == (start, end, duration)
            assert F(slot['gamma']) == gamma and F(slot['Mmax_Nm']) == moment and F(slot['Mmin_Nm']) == moment * F(1, 5)
            assert slot['nominal_energy_cards'] == [{'printed_Gc_J_m2': str(gc), 'Gmax_J_m2': str(gamma * gc), 'Gmin_J_m2': str(gamma * gc * F(1, 25))} for gc in [1359, 1360]], 'nominal energy cards'
            assert slot['observations'] == len(group) and slot['status'] == ('OBSERVED' if group else 'ABSENT_IN_ADMITTED_FILE')
            assert slot['first_source_N'] == (group[0][0] if group else None) and slot['last_source_N'] == (group[-1][0] if group else None)
            expected = {'gamma_mismatch_rows': sum(x[1] != gamma for x in group),
                'zero_offset_outside_rows': sum(x[0] <= start or x[0] > end for x in group),
                'off_nominal_grid_rows': sum(x[0] % 10 != 0 for x in group), 'nominal_grid_points': duration // 10,
                'observed_grid_points': len({x[0] for x in group} & set(range(start + 10, end + 1, 10)))}
            expected['missing_nominal_grid_points'] = expected['nominal_grid_points'] - expected['observed_grid_points']
            for k, v in expected.items():
                assert slot[k] == v, (expected_name, block, k)
                if k in counts:
                    counts[k] += v
            counts['plan_slots'] += 1
            counts['observed_blocks' if group else 'absent_blocks'] += 1
            if group:
                low.append(max(x[0] for x in group) - end)
                high.append(min(x[0] for x in group) - start - 1)
                scopes.append((expected_name + ':block:' + str(block), group))
            start = end
        lower, upper = max(low), min(high)
        assert r['integer_cycle_offset_interval'] == ([lower, upper] if lower <= upper else None), 'clock intersection'
        gaps = {}
        transitions = []
        ends = []
        total = 0
        for p in plan:
            total += p[3]
            ends.append(total)
        for x, y in zip(rows, rows[1:]):
            gap = str(y[0] - x[0])
            gaps[gap] = gaps.get(gap, 0) + 1
            if x[2] != y[2]:
                boundary = ends[x[2] - 1]
                transitions.append({'from_block': x[2], 'to_block': y[2], 'last_previous_N': x[0],
                    'first_next_N': y[0], 'planned_boundary': boundary,
                    'boundary_in_halfopen_observation_gap': x[0] <= boundary < y[0]})
        assert r['transitions'] == transitions and r['source_consecutive_gap_counts'] == gaps, 'gap/transition preservation'
        counts['transitions'] += len(transitions)
        assert len(r['scopes']) == len(scopes)
        for (name, group), q in zip(scopes, r['scopes'], strict=True):
            values = [x[3] for x in group]
            e = suffix_floor(values)
            assert q['scope'] == name and q['rows'] == len(values) and F(q['minimum_allowance_mm']) == e
            pair = q['critical_pair_indices']
            if e:
                i, j = pair
                assert 0 <= i < j < len(values) and values[i] - values[j] == 2 * e, 'sharp critical pair'
            else:
                assert pair is None
            assert q['path_mm'] == recover(values, e), 'complete attaining path'
            assert q['allowance_screens'] == [{'allowance_mm': str(b), 'feasible': b >= e} for b in [F(1, 40), F(1, 20), F(1, 10)]], 'conditional resolution screens'
            counts['scopes'] += 1
            counts['screen_roles'] += 3
            counts['screen_feasible'] += sum(s['feasible'] for s in q['allowance_screens'])
            counts['path_coordinates'] += len(values)
        record_summaries.append({'record': expected_name, 'first_N': rows[0][0], 'last_N': rows[-1][0],
            'rows': len(rows), 'clock_offset_integer_interval': r['integer_cycle_offset_interval'],
            'absent_blocks': [s['block'] for s in r['slots'] if not s['observations']],
            'whole_minimum_allowance_mm': r['scopes'][0]['minimum_allowance_mm'],
            'whole_screens': r['scopes'][0]['allowance_screens']})
    assert counts['source_rows'] == 16777 and counts['source_numeric_cells'] == 100662 and counts['observed_blocks'] == 46
    return {'status': 'PASS', 'version': record.VERSION, 'counts': counts, 'records': record_summaries,
        'primary_kernel_or_study_imported': False, 'two_transcriptions_share_one_assessor': True,
        'physical_clock_or_error_calibrated': False, 'author_fatigue_model_reproduced': False}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['capture', 'replay'])
    p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--study-sha256', required=True)
    p.add_argument('--audit-sha256')
    a = p.parse_args()
    record.checked(a.freeze_sha256)
    source = record.HERE / 'results/study.json'
    assert record.sha(source) == a.study_sha256, 'external study pin'
    result = verify(record.load(source))
    result['study_sha256'] = a.study_sha256
    path = record.HERE / 'results/audit.json'
    if a.mode == 'capture':
        record.write(path, result)
    else:
        assert record.sha(path) == a.audit_sha256 and path.read_bytes() == record.encoded(result), 'exact audit replay'
    print(json.dumps({'status': 'PASS', 'audit_sha256': record.sha(path), 'counts': result['counts']}))
