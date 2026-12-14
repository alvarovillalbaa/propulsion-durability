"""First capture/exact replay of all observed versus printed planned blocks."""
import argparse
from fractions import Fraction as F
import importlib.util
import json
import kernel
import record


def calculate():
    plans = kernel.schedule(record.load(record.HERE / 'schedule.json'))
    path = record.OWNER / 'successors/delamination-block-v1/block_model.py'
    spec = importlib.util.spec_from_file_location('_methods_old_parser', path)
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    reports = []
    for name in ['ExpDataT11B05DEM01.txt', 'ExpDataT12B02DEM02.txt']:
        path = record.OWNER / 'successors/delamination-block-v1/source' / name
        rows = [(n, g, b, F(a, 10000), v, q) for n, g, b, a, v, q in parser.parse(path.read_bytes())]
        d = kernel.analyze(name, rows, plans)
        d.update({'source_sha256': record.sha(path), 'numeric_sha256': record.numeric_digest(rows)})
        reports.append(d)
    return {'version': record.VERSION, 'methods_sha256': record.sha(record.HERE / 'methods.json'),
        'schedule_sha256': record.sha(record.HERE / 'schedule.json'), 'source_rows': sum(r['rows'] for r in reports),
        'source_numeric_cells': sum(r['rows'] for r in reports) * 6, 'energy_ratio_exact': '1/25', 'records': reports,
        'source_assessors': 1, 'physical_validation': False, 'native_admission': False,
        'resolution_is_error_bound': False, 'specimen_failure_labels_created': 0}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['capture', 'replay'])
    p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--study-sha256')
    a = p.parse_args()
    record.checked(a.freeze_sha256)
    path = record.HERE / 'results/study.json'
    if a.mode == 'replay':
        assert record.sha(path) == a.study_sha256
    report = calculate()
    if a.mode == 'capture':
        record.write(path, report)
    else:
        assert path.read_bytes() == record.encoded(report), 'exact study replay'
    print(json.dumps({'status': 'PASS', 'study_sha256': record.sha(path), 'rows': report['source_rows']}))
