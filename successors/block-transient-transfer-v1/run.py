"""Fit delamination rates in one specimen and score them on the other."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
import json
from pathlib import Path
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
INTAKE = HERE.parent / 'delamination-block-v1'
LAW = HERE.parent / 'load-rate-law-v1'
sys.path.insert(0, str(INTAKE))
import block_model
import block_records as record
sys.path.pop(0)


class Block(NamedTuple):
    number: int
    load: Q
    first_row: int
    start_cycle: int
    start_coordinate: int
    points: list[tuple[int, int]]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def source(p):
    histories = {}
    for name in p['records']:
        rows = block_model.parse((INTAKE / 'source' / name).read_bytes())
        runs = []
        for left, right in block_model.blocks(rows):
            cycle, load, number, coordinate, _, _ = rows[left]
            later = []
            for n, g, b, x, _, _ in rows[left + 1:right]:
                need(b == number and g == load, 'literal fixed nominal load and block membership')
                later.append((n - cycle, x - coordinate))
            need(later, 'scored observations after each anchor')
            runs.append(Block(number, load, left, cycle, coordinate, later))
        histories[name] = runs
    return histories


def constant(steps):
    xx = sum(weight * t*t for t, _, weight in steps)
    xy = sum(weight * t*y for t, y, weight in steps)
    return max(Q(0), xy/xx)


def transient(steps, h, common):
    a = b = c = d = e = Q(0)
    for t, y, weight in steps:
        x, z = min(t, h), max(t - h, 0)
        a += weight*x*x
        b += weight*x*z
        c += weight*z*z
        d += weight*x*y
        e += weight*z*y
    determinant = a*c - b*b
    if determinant == 0:
        return common, common, False
    candidates = [(max(Q(0), d/a), Q(0)), (Q(0), max(Q(0), e/c))]
    unconstrained = ((c*d-b*e)/determinant, (a*e-b*d)/determinant)
    if min(unconstrained) >= 0:
        candidates.append(unconstrained)

    def loss(pair):
        x, y = pair
        return a*x*x + 2*b*x*y + c*y*y - 2*d*x - 2*e*y

    return *min(candidates, key=loss), True


def train(blocks, breaks):
    grouped = defaultdict(list)
    for block in blocks:
        grouped[block.load].append(block)
    models = {}
    for load, group in sorted(grouped.items()):
        points = [(t, y, Q(1, len(block.points))) for block in group for t, y in block.points]
        baseline = constant(points)
        fits = {}
        for h in breaks:
            first, later, identified = transient(points, h, baseline)
            fits[f'split_{h}'] = {'rates': [first, later], 'both_rates_identified': identified}
        models[str(load)] = {'training_blocks': [block.number for block in group],
                             'training_last_elapsed': max(t for t, _, _ in points),
                             'baseline_rate': baseline, 'transients': fits}
    return models


def predict(card, t, breaks):
    output = {'persistence': Q(0), 'constant': t*card['baseline_rate']}
    for h in breaks:
        key = f'split_{h}'
        first, later = card['transients'][key]['rates']
        output[key] = first*min(t, h) + later*max(t-h, 0)
    return output


def score(block, card, breaks):
    errors = defaultdict(list)
    for t, observed in block.points:
        for name, growth in predict(card, t, breaks).items():
            errors[name].append((growth - observed) / 10000)
    return {'block': block.number, 'load': block.load, 'start_row': block.first_row,
            'start_cycle': block.start_cycle, 'anchor_coordinate_mm': Q(block.start_coordinate, 10000),
            'rows': len(block.points), 'last_elapsed': block.points[-1][0],
            'queries_beyond_training_span': sum(t > card['training_last_elapsed'] for t, _ in block.points),
            'errors': {name: {'MAE_mm': sum(map(abs, values))/len(values),
                              'max_mm': max(map(abs, values)), 'final_signed_mm': values[-1]}
                       for name, values in errors.items()}}


def summarize(rows):
    return {name: {
        'block_mean_MAE_mm': sum(b['errors'][name]['MAE_mm'] for b in rows)/len(rows),
        'row_mean_MAE_mm': sum(b['errors'][name]['MAE_mm']*b['rows'] for b in rows)/sum(b['rows'] for b in rows),
        'max_mm': max(b['errors'][name]['max_mm'] for b in rows),
        'blocks_beating_constant': sum(b['errors'][name]['MAE_mm'] < b['errors']['constant']['MAE_mm'] for b in rows),
    } for name in rows[0]['errors']}


def study(p, pin, histories, ledger):
    primary = f"split_{p['primary_breakpoint_cycles']}"
    breaks = [p['primary_breakpoint_cycles'], *p['sensitivity_breakpoint_cycles']]
    comparisons = []
    for training, target in (p['records'], list(reversed(p['records']))):
        models = train(histories[training], breaks)
        need(models.keys() == {str(b.load) for b in histories[target]}, 'complete shared nominal loads')
        scores = [score(block, models[str(block.load)], breaks) for block in histories[target]]
        comparisons.append({'train': training, 'test': target, 'cards': models,
                            'blocks': scores, 'scores': summarize(scores)})
    blocks = [block for comparison in comparisons for block in comparison['blocks']]
    counts = {'source_rows': sum(b['rows'] + 1 for b in blocks), 'observed_blocks': len(blocks),
              'absent_blocks': sum(r['status'] == 'NOT_OBSERVED' for r in ledger),
              'scored_coordinates': sum(b['rows'] for b in blocks),
              'score_roles': sum(b['rows'] * len(b['errors']) for b in blocks),
              'queries_beyond_training_span': sum(b['queries_beyond_training_span'] for b in blocks)}
    need(all(counts[name] == p[name] for name in ('source_rows', 'observed_blocks', 'absent_blocks')),
         'complete archive coverage')
    return {'status': 'PASS', 'version': p['version'], 'freeze_sha256': pin,
            'counts': counts, 'slot_ledger': ledger, 'comparisons': comparisons, 'pooled': summarize(blocks),
            'both_directions_improve': all(row['scores'][primary]['block_mean_MAE_mm'] <
                                           row['scores']['constant']['block_mean_MAE_mm'] for row in comparisons)}


def main():
    from independent import verify

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('capture', 'replay'))
    cli.add_argument('--freeze-sha256', required=True)
    args = cli.parse_args()
    frozen, pin = HERE / 'freeze.json', args.freeze_sha256
    need(record.sha(frozen) == pin, 'externally pinned run')
    freeze, p = [record.load(HERE / name) for name in ('freeze.json', 'protocol.json')]
    need(freeze['version'] == p['version'] and freeze['before_first_calculation'], 'same registered design')
    for base, manifest in ((HERE, freeze['files_sha256']), (OWNER, p['source_files_sha256'])):
        for path, digest in manifest.items():
            need(record.sha(base / path) == digest, f'unchanged source {path}')
    capture, dest = args.mode == 'capture', HERE / 'results'

    def retain(name, result):
        path = dest / f'{name}.json'
        if capture:
            record.write(path, result)
        else:
            need(record.encoded(result) == path.read_bytes(), f'exact replay {name}')

    if capture:
        dest.mkdir()
        retain('first-attempt', {'freeze_sha256': pin, 'exclusive': True})
    previous = record.load(LAW / 'results/study.json')
    need(previous['status'] == 'PASS', 'accepted source ledger')
    result = study(p, pin, source(p), previous['slot_ledger'])
    retain('study', result)
    retain('audit', verify(p, result))
    print(json.dumps({'status': 'PASS', 'counts': result['counts'],
                      'scientific_sha256': {name: record.sha(dest / f'{name}.json')
                                            for name in ('study', 'audit')}}, sort_keys=True))


if __name__ == '__main__':
    main()
