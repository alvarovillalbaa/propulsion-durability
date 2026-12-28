"""First capture/exact replay of conditional switch and load-functional bounds."""
import argparse
from fractions import Fraction as F
import importlib.util
import json
import kernel
import record


def calculate():
    plan = record.load(record.OWNER / 'successors/delamination-methods-v1/schedule.json')['rows']
    spec = importlib.util.spec_from_file_location('_timing_old_parser', record.OWNER / 'successors/delamination-block-v1/block_model.py')
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    caps = record.load(record.HERE / 'protocol.json')['resource_caps']
    reports = []
    for name in ['ExpDataT11B05DEM01.txt', 'ExpDataT12B02DEM02.txt']:
        path = record.OWNER / 'successors/delamination-block-v1/source' / name
        rows = [(n, g, b, F(a, 10000), v, q) for n, g, b, a, v, q in parser.parse(path.read_bytes())]
        case = kernel.analyze(rows, plan, caps)
        case.update({'record': name, 'rows': len(rows), 'source_sha256': record.sha(path), 'numeric_sha256': record.numeric_digest(rows)})
        reports.append(case)
    return {'version': record.VERSION, 'records': reports, 'source_rows': sum(r['rows'] for r in reports),
        'source_numeric_cells': sum(r['rows'] for r in reports) * 6, 'plan_sha256': record.sha(record.OWNER / 'successors/delamination-methods-v1/schedule.json'),
        'limits': {'physical_validation': False, 'physical_delays_identified': False, 'native_admission': False,
            'full_first_last_block_durations_identified': False, 'piecewise_constant_actual_load_verified': False,
            'fatigue_damage_or_life_inferred': False, 'new_specimen_failure_labels': 0}}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['capture', 'replay'])
    p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--study-sha256')
    a = p.parse_args()
    record.checked(a.freeze_sha256)
    path = record.HERE / 'results/study.json'
    if a.mode == 'replay':
        assert record.sha(path) == a.study_sha256, 'external study pin'
    d = calculate()
    if a.mode == 'capture':
        record.write(path, d)
    else:
        assert path.read_bytes() == record.encoded(d), 'exact study replay'
    print(json.dumps({'status': 'PASS', 'study_sha256': record.sha(path), 'rows': d['source_rows']}))
