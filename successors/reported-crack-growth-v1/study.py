"""Frozen complete intake of reported observations; no fitted fatigue law."""
import argparse
import model
import record


def build(freeze):
    record.checked(freeze)
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': freeze, 'source_sha256': record.sha(record.HERE/'source/NASA-TN-D-8224.pdf'),
        'table_sha256': record.sha(record.HERE/'table-I.csv'), **model.build(model.parse((record.HERE/'table-I.csv').read_bytes())),
        'new_measurements': 0, 'untouched_holdout': False, 'physical_specimen_IDs_authenticated': False, 'source_transcription_assessors': 1,
        'native_predictor_training_or_scoring': False, 'fatigue_law_or_growth_coefficient_fitted': False, 'dimensional_life_prediction': False,
        'physical_uncertainty_bounds': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=['capture', 'replay']); p.add_argument('--freeze-sha256', required=True); p.add_argument('--study-sha256'); a = p.parse_args()
    obj = build(a.freeze_sha256); path = record.HERE/'results/study.json'
    if a.mode == 'capture': record.write(path, obj)
    elif record.sha(path) != a.study_sha256 or path.read_bytes() != record.encoded(obj): raise ValueError('exact study replay')
    print({'status': 'PASS', 'mode': a.mode, 'sha256': record.sha(path), 'counts': obj['counts']})
