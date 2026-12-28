"""Cross-specimen prediction using a finite load-step transient."""

import argparse
from fractions import Fraction as Q
import importlib.util
import json
from pathlib import Path

from fit import coefficients, feature, statistics

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent / 'block-transient-transfer-v1'
PRIOR = 'docs/results/2026/11-25/block-transient-transfer-verification.json'

spec = importlib.util.spec_from_file_location('frozen_transient', PARENT / 'run.py')
transient = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transient)
record, need = transient.record, transient.need


def bind(protocol):
    need(record.sha(OWNER / PRIOR) == protocol['bound_parent_receipt_sha256'], 'accepted parent receipt')
    receipt = record.load(OWNER / PRIOR)
    need(receipt['status'] == 'PASS', 'previous owner verification')
    for file, sha in receipt['files_sha256'].items():
        need(record.sha(OWNER.parent / file) == sha, f'same parent evidence {file}')
    design, parent = [record.load(PARENT / path) for path in ('protocol.json', 'results/study.json')]
    for file, sha in design['source_files_sha256'].items():
        need(record.sha(OWNER / file) == sha, f'bound source {file}')
    need(parent['counts'] == receipt['counts'], 'exact parent cohort')
    return design, parent


def legs(protocol):
    durations = [protocol['primary_decay_cycles'], *protocol['sensitivity_decay_cycles']]
    return [('constant', 0), *((mode, H) for H in durations for mode in protocol['modes'])]


def name(mode, H):
    return f'{mode}_{H}' if H else mode


def score(block, previous, fit):
    errors = {}
    for (mode, H), (gain, steady) in fit.items():
        residuals = [(steady[block.load]*t + gain*feature(t, previous, block.load, mode, H)-y)/10000
                     for t, y in block.points]
        absolute = list(map(abs, residuals))
        errors[name(mode, H)] = {'MAE_mm': sum(absolute)/len(absolute), 'max_mm': max(absolute),
                                 'final_signed_mm': residuals[-1]}
    return errors


def summary(scored):
    groups = {'all': scored,
              'downstep': [b for b in scored if b['load'] < b['previous_load']],
              'upstep': [b for b in scored if b['load'] > b['previous_load']],
              'flat': [b for b in scored if b['load'] == b['previous_load']],
              'seen_pair': [b for b in scored if b['pair_in_training']],
              'unseen_pair': [b for b in scored if not b['pair_in_training']]}
    return {label: {'blocks': len(rows), 'coordinates': sum(b['rows'] for b in rows),
                    'errors': transient.summarize(rows) if rows else {}}
            for label, rows in groups.items()}


def fit_and_score(protocol, histories, train, test):
    known = [(prev.load, block) for prev, block in zip(histories[train], histories[train][1:])
             if block.number == prev.number + 1]
    fit = {(mode, H): coefficients(statistics(known, mode, H)) for mode, H in legs(protocol)}
    pairs = {(prev, block.load) for prev, block in known}
    spans = {g: max(b.points[-1][0] for _, b in known if b.load == g) for _, g in pairs}
    rows = []
    previous = None
    for block in histories[test]:
        row = {'block': block.number, 'load': block.load, 'start_row': block.first_row,
               'start_cycle': block.start_cycle, 'anchor_coordinate_mm': Q(block.start_coordinate, 10000),
               'rows': len(block.points)}
        if previous is None or previous.number + 1 != block.number:
            row['status'] = 'no_adjacent_predecessor'
        else:
            need(block.load in spans, 'shared current load has training support')
            row.update(status='scored', previous_load=previous.load,
                       pair_in_training=(previous.load, block.load) in pairs,
                       queries_beyond_training_span=sum(t > spans[block.load] for t, _ in block.points),
                       errors=score(block, previous.load, fit))
        rows.append(row)
        previous = block
    return {'train': train, 'test': test, 'train_blocks': len(known), 'blocks': rows,
            'models': {name(*arm): {'interaction_1e4mm_per_cycle': gamma,
                                    'steady_1e4mm_per_cycle': {str(g): rate for g, rate in steady.items()}}
                       for arm, (gamma, steady) in fit.items()},
            'summary': summary([row for row in rows if row['status'] == 'scored'])}


def analyze(protocol, pin, design, previous):
    histories = transient.source(design)
    first, second = design['records']
    comparisons = [fit_and_score(protocol, histories, a, b) for a, b in ((first, second), (second, first))]
    rows = [row for comparison in comparisons for row in comparison['blocks']]
    scored = [row for row in rows if row['status'] == 'scored']
    counts = {'source_rows': sum(b['rows']+1 for b in rows), 'observed_blocks': len(rows),
              'absent_blocks': previous['counts']['absent_blocks'], 'scored_blocks': len(scored),
              'scored_coordinates': sum(b['rows'] for b in scored)}
    need(all(counts[k] == previous['counts'][k] for k in ('source_rows', 'observed_blocks', 'absent_blocks')),
         'complete raw roster and absence ledger')
    pooled = summary(scored)
    key = name('downstep', protocol['primary_decay_cycles'])
    uniform = name('age', protocol['primary_decay_cycles'])
    paired = [c['summary']['all']['errors'] for c in comparisons]
    primary = {f'beats_{arm}_in_both': all(a[key]['block_mean_MAE_mm'] < a[arm]['block_mean_MAE_mm'] for a in paired)
               for arm in ('constant', uniform)}
    return {'status': 'PASS', 'version': protocol['version'], 'freeze_sha256': pin, 'counts': counts,
            'slot_ledger': previous['slot_ledger'], 'comparisons': comparisons, 'pooled': pooled, 'primary': primary}


def main():
    from independent import verify

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('capture', 'replay'))
    cli.add_argument('--freeze-sha256', required=True)
    args = cli.parse_args()
    pin = record.sha(HERE / 'freeze.json')
    need(pin == args.freeze_sha256, 'externally pinned freeze')
    freeze, protocol = [record.load(HERE / path) for path in ('freeze.json', 'protocol.json')]
    need(freeze['version'] == protocol['version'] and freeze['before_first_calculation'], 'registered experiment')
    for path, sha in freeze['files_sha256'].items():
        need(record.sha(HERE / path) == sha, f'frozen source {path}')
    capture, out = args.mode == 'capture', HERE / 'results'

    def retain(key, value):
        file = out / f'{key}.json'
        if capture:
            record.write(file, value)
        else:
            need(file.read_bytes() == record.encoded(value), f'byte-identical {key}')

    if capture:
        out.mkdir()
        retain('first-attempt', {'exclusive': True, 'freeze_sha256': pin})
    design, previous = bind(protocol)
    result = analyze(protocol, pin, design, previous)
    retain('study', result)
    retain('audit', verify(protocol, design, previous, result))
    print(json.dumps({'status': 'PASS', 'counts': result['counts'],
                      'scientific_sha256': {key: record.sha(out / f'{key}.json') for key in ('study', 'audit')}}))


if __name__ == '__main__':
    main()
