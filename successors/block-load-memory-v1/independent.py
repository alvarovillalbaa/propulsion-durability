"""Reparse the raw block history and certify every fitted coefficient."""

from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path
import sys

INTAKE = Path(__file__).resolve().parents[1] / 'delamination-block-v1'
sys.path.insert(0, str(INTAKE))
from block_audit import parse
sys.path.pop(0)


def check(condition, label):
    if not condition:
        raise ValueError(label)


def contribution(arm, elapsed, old, new):
    if arm == 'constant':
        return Q(0)
    mode, horizon = arm.split('_')
    H = int(horizon)
    extent = min(elapsed, H)
    end_rate = Q(H-extent, H)
    exposure = extent*(1+end_rate)/2
    scale = (old-new if mode == 'downstep' else new-old) if mode != 'age' else Q(1)
    return exposure*max(Q(0), scale)


def paired(raw_blocks):
    for before, rows in zip(raw_blocks, raw_blocks[1:]):
        if before[-1][2] == rows[0][2]-1:
            yield before[-1][1], rows


def valid_fit(known, arm, card):
    beta, gamma = card['steady_1e4mm_per_cycle'], card['interaction_1e4mm_per_cycle']
    base_gradient = defaultdict(Q)
    memory_gradient = Q(0)
    for previous, rows in known:
        n0, g, _, x0, _, _ = rows[0]
        weight = Q(1, len(rows)-1)
        for n, load, _, x, _, _ in rows[1:]:
            d = n-n0
            check(g == load, 'literal same load within training block')
            memory = contribution(arm, d, previous, g)
            residual = weight*(beta[str(g)]*d+gamma*memory-(x-x0))
            base_gradient[str(g)] += d*residual
            memory_gradient += memory*residual
    check(base_gradient.keys() == beta.keys(), 'exact training load roster')
    for load, slope in beta.items():
        check(slope >= 0 and base_gradient[load] >= 0 and slope*base_gradient[load] == 0,
              'nonnegative steady rate and optimum complementarity')
    check(gamma >= 0 and memory_gradient >= 0 and gamma*memory_gradient == 0 and
          (arm != 'constant' or gamma == 0), 'nonnegative interaction and optimum complementarity')
    return len(beta)+1


def check_summary(rows, summary):
    conditions = {'all': lambda b: True,
                  'upstep': lambda b: b['load'] > b['previous_load'],
                  'downstep': lambda b: b['load'] < b['previous_load'],
                  'flat': lambda b: b['load'] == b['previous_load'],
                  'seen_pair': lambda b: b['pair_in_training'],
                  'unseen_pair': lambda b: not b['pair_in_training']}
    check(summary.keys() == conditions.keys(), 'all inclusion strata')
    for label, admit in conditions.items():
        matched = [row for row in rows if admit(row)]
        report = summary[label]
        coordinates = sum(b['rows'] for b in matched)
        check((report['blocks'], report['coordinates']) == (len(matched), coordinates), 'stratum support')
        if not matched:
            check(not report['errors'], 'empty stratum metrics')
            continue
        check(report['errors'].keys() == matched[0]['errors'].keys(), 'scoring arm roster')
        for arm, stats in report['errors'].items():
            errors = [b['errors'][arm] for b in matched]
            expected = {'block_mean_MAE_mm': sum(item['MAE_mm'] for item in errors)/len(matched),
                        'row_mean_MAE_mm': sum(e['MAE_mm']*b['rows'] for e, b in zip(errors, matched))/coordinates,
                        'max_mm': max(e['max_mm'] for e in errors),
                        'blocks_beating_constant': sum(e['MAE_mm'] < b['errors']['constant']['MAE_mm']
                                                       for e, b in zip(errors, matched))}
            check(stats == expected, 'same aggregate scores')


def verify(protocol, design, parent, result):
    data, positions = {}, {}
    for file in design['records']:
        raw, bounds = parse((INTAKE / 'source' / file).read_bytes())
        data[file] = [raw[a:b] for a, b in bounds]
        positions[file] = [a for a, _ in bounds]
    blocked = [b for batches in data.values() for b in batches]
    count = {'source_rows': sum(map(len, blocked)), 'observed_blocks': len(blocked),
             'absent_blocks': sum(s['status']=='NOT_OBSERVED' for s in parent['slot_ledger']),
             'scored_blocks': 0, 'scored_coordinates': 0}
    horizons = [protocol['primary_decay_cycles'], *protocol['sensitivity_decay_cycles']]
    arms = {'constant', *(f'{mode}_{h}' for mode in protocol['modes'] for h in horizons)}
    checked_coefficients = 0
    pooled = []
    for comparison, former in zip(result['comparisons'], parent['comparisons'], strict=True):
        train, test = comparison['train'], comparison['test']
        check((train, test) == (former['train'], former['test']) and train != test, 'same specimen split')
        known = list(paired(data[train]))
        check(len(known)==comparison['train_blocks'] and comparison['models'].keys()==arms, 'matched training arms')
        support = {(old, rows[0][1]) for old, rows in known}
        span = {g: max(rows[-1][0]-rows[0][0] for _, rows in known if rows[0][1] == g)
                for _, g in support}
        for arm, card in comparison['models'].items():
            checked_coefficients += valid_fit(known, arm, card)
        per_test = []
        previous = None
        for lines, first_row, report in zip(data[test], positions[test], comparison['blocks'], strict=True):
            n0, g, block, x0, _, _ = lines[0]
            check((first_row, n0, g, block, Q(x0, 10000), len(lines)-1) ==
                  (report['start_row'], report['start_cycle'], report['load'], report['block'],
                   report['anchor_coordinate_mm'], report['rows']), 'same literal origin')
            old = previous[-1][1] if previous and previous[-1][2] == block-1 else None
            previous = lines
            if old is None:
                check(report['status']=='no_adjacent_predecessor' and 'errors' not in report,
                      'preserved missing predecessor')
                continue
            check(report['status']=='scored' and (report['previous_load'], report['pair_in_training']) ==
                  (old, (old, g) in support), 'same directed transition')
            for arm, card in comparison['models'].items():
                beta, gamma = card['steady_1e4mm_per_cycle'][str(g)], card['interaction_1e4mm_per_cycle']
                signed = []
                for n, label, _, x, _, _ in lines[1:]:
                    check(label==g, 'constant nominal load label in test block')
                    d = n-n0
                    signed.append((x0+beta*d+gamma*contribution(arm, d, old, g)-x)/10000)
                values = list(map(abs, signed))
                check(report['errors'][arm] == {'MAE_mm': sum(values)/len(values), 'max_mm': max(values),
                                                'final_signed_mm': signed[-1]}, 'independent prediction scores')
            check(report['queries_beyond_training_span'] == sum(n-n0 > span[g] for n, *_ in lines[1:]),
                  'same elapsed-time extrapolations')
            count['scored_blocks'] += 1
            count['scored_coordinates'] += len(lines)-1
            per_test.append(report)
        check_summary(per_test, comparison['summary'])
        pooled.extend(per_test)
    check_summary(pooled, result['pooled'])
    main = f"downstep_{protocol['primary_decay_cycles']}"
    age = f"age_{protocol['primary_decay_cycles']}"
    for arm in ('constant', age):
        metrics = [c['summary']['all']['errors'] for c in result['comparisons']]
        check(result['primary'][f'beats_{arm}_in_both'] == all(m[main]['block_mean_MAE_mm'] <
                                                              m[arm]['block_mean_MAE_mm'] for m in metrics),
              'same primary directional decision')
    check(count == result['counts'] and result['slot_ledger'] == parent['slot_ledger'],
          'complete cohort including archived absences')
    return {'status': 'PASS', 'freeze_sha256': result['freeze_sha256'], 'counts': count,
            'certified_coefficient_conditions': checked_coefficients,
            'checked_signed_prediction_errors': count['scored_coordinates']*len(arms)}
