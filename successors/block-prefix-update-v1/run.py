"""Freeze and replay early-observation updates for the two measured specimens."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

from model import score, summarize


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent / 'block-transient-transfer-v1'
INTAKE = HERE.parent / 'delamination-block-v1'
sys.path.insert(0, str(INTAKE))
import block_records as records
sys.path.pop(0)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def bound_parent(protocol):
    for file, sha in protocol['source_files_sha256'].items():
        require(records.sha(OWNER / file) == sha, f'unchanged registered source {file}')
    design = records.load(PARENT / 'protocol.json')
    require(design['records'] == protocol['records'] and
            design['primary_breakpoint_cycles'] == protocol['parent_breakpoint_cycles'], 'inherited rate regime')
    parent = records.load(PARENT / 'results/study.json')
    audit = records.load(PARENT / 'results/audit.json')
    require(parent['status'] == audit['status'] == 'PASS' and parent['counts'] == audit['counts'] and
            parent['freeze_sha256'] == audit['freeze_sha256'] == records.sha(PARENT / 'freeze.json'),
            'accepted earlier experiment')
    spec = importlib.util.spec_from_file_location('block_transient_source', PARENT / 'run.py')
    source = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source)
    return parent, source


def analyze(protocol, pin, parent, histories):
    windows = []
    arms = protocol['arms']
    cutoffs = [protocol['primary_cutoff_cycles'], *protocol['sensitivity_cutoffs_cycles']]
    switch = protocol['parent_breakpoint_cycles']
    all_roles = []
    for heldout in parent['comparisons']:
        train, test = heldout['train'], heldout['test']
        require(train != test and {train, test} == set(protocol['records']), 'whole other-specimen calibration')
        blocks = histories[test]
        for block, earlier in zip(blocks, heldout['blocks'], strict=True):
            require([block.number, block.first_row, block.start_cycle, len(block.points)] ==
                    [earlier['block'], earlier['start_row'], earlier['start_cycle'], earlier['rows']],
                    'inherited anchored block membership')
        for cutoff in cutoffs:
            scored = [score(block, heldout['cards'][str(block.load)], cutoff, switch, arms) for block in blocks]
            all_roles.extend(scored)
            windows.append({'train': train, 'test': test, 'cutoff_cycles': cutoff,
                            'blocks': scored, 'summary': summarize(scored, arms)})
    aggregates = []
    for cutoff in cutoffs:
        heldout = [b for window in windows if window['cutoff_cycles'] == cutoff for b in window['blocks']]
        aggregates.append({'cutoff_cycles': cutoff, 'admitted_blocks': sum(b['status'] == 'scored' for b in heldout),
                           'summary': summarize(heldout, arms)})
    eligible = [b for b in all_roles if b['status'] == 'scored']
    counts = {name: parent['counts'][name] for name in ('source_rows', 'observed_blocks', 'absent_blocks')}
    require(all(counts[name] == protocol[name] for name in counts) and
            len(all_roles) == counts['observed_blocks'] * len(cutoffs), 'complete scoring and absence ledger')
    counts.update({'cutoff_block_roles': len(all_roles), 'admitted_roles': len(eligible),
                   'excluded_roles': len(all_roles) - len(eligible),
                   'cutoff_coordinate_roles': sum(b['scored_rows'] for b in eligible),
                   'score_roles': sum(b['scored_rows'] * len(arms) for b in eligible)})
    return {'status': 'PASS', 'version': protocol['version'], 'freeze_sha256': pin, 'counts': counts,
            'previous_experiment_sha256': records.sha(PARENT / 'results/study.json'),
            'slot_ledger': parent['slot_ledger'], 'windows': windows, 'pooled': aggregates}


def main():
    from independent import verify

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('capture', 'replay', 'preflight'))
    cli.add_argument('--freeze-sha256')
    args = cli.parse_args()
    protocol = records.load(HERE / 'protocol.json')
    parent, source = bound_parent(protocol)
    if args.mode == 'preflight':
        print(json.dumps({'status': 'PASS', 'parent_counts': parent['counts']}))
        return
    frozen = HERE / 'freeze.json'
    require(records.sha(frozen) == args.freeze_sha256, 'externally bound freeze')
    manifest = records.load(frozen)
    require(manifest['version'] == protocol['version'] and manifest['before_first_calculation'],
            'frozen before first calculation')
    for name, sha in manifest['files_sha256'].items():
        require(records.sha(HERE / name) == sha, f'frozen file {name}')
    capture, folder = args.mode == 'capture', HERE / 'results'

    def retain(name, value):
        path = folder / f'{name}.json'
        if capture:
            records.write(path, value)
        else:
            require(path.read_bytes() == records.encoded(value), f'byte-identical result {name}')

    if capture:
        folder.mkdir()
        retain('first-attempt', {'exclusive': True, 'freeze_sha256': args.freeze_sha256})
    result = analyze(protocol, args.freeze_sha256, parent, source.source(protocol))
    retain('study', result)
    retain('audit', verify(protocol, parent, result))
    print(json.dumps({'status': 'PASS', 'counts': result['counts'],
                      'scientific_sha256': {k: records.sha(folder / f'{k}.json') for k in ('study', 'audit')}}))


if __name__ == '__main__':
    main()
