"""Read source rows independently and certify all constrained fits and errors."""

from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent / 'delamination-block-v1'
sys.path.insert(0, str(ROOT))
from block_audit import parse
sys.path.pop(0)


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def read(p):
    traces = {}
    for name in p['records']:
        rows, sections = parse((ROOT / 'source' / name).read_bytes())
        traces[name] = {rows[a][2]: (a, [(n, g, x) for n, g, b, x, _, _ in rows[a:z]])
                        for a, z in sections}
    return traces


def fit_check(blocks, model, breaks):
    constant = model['baseline_rate']
    slope_gradient = Q(0)
    gradients = {h: [Q(0), Q(0), Q(0), Q(0), Q(0)] for h in breaks}
    maximum = 0
    for block in blocks:
        n0, _, x0 = block[0]
        factor = Q(1, len(block) - 1)
        for n, _, x in block[1:]:
            elapsed, value = n-n0, x-x0
            maximum = max(maximum, elapsed)
            slope_gradient += elapsed * (elapsed*constant - value) * factor
            for h in breaks:
                first, later = model['transients'][f'split_{h}']['rates']
                z = max(elapsed-h, 0)
                e = elapsed-z
                error = elapsed*first + z*(later-first) - value
                terms = (e*error, z*error, e*e, z*z, e*z)
                for i, term in enumerate(terms):
                    gradients[h][i] += term * factor
    require(constant >= 0 and slope_gradient >= 0 and constant*slope_gradient == 0,
            'nonnegative constant least-squares certificate')
    require(model['training_last_elapsed'] == maximum, 'maximum source support')
    for h, (g0, g1, u, v, w) in gradients.items():
        fit = model['transients'][f'split_{h}']
        r0, r1 = fit['rates']
        identified = u*v > w*w
        require(r0 >= 0 and r1 >= 0 and g0 >= 0 and g1 >= 0 and r0*g0 == r1*g1 == 0,
                'nonnegative two-rate optimality certificate')
        require(fit['both_rates_identified'] == identified and (identified or r0 == r1 == constant),
                'registered rank-deficient fallback')


def observed_scores(rows, card, breaks):
    x0, _, y0 = rows[0]
    models = {'persistence': (Q(0), Q(0), 0),
              'constant': (card['baseline_rate'], Q(0), 0)}
    for h in breaks:
        a, b = card['transients'][f'split_{h}']['rates']
        models[f'split_{h}'] = (a, b-a, h)
    scores = {}
    for name, (rate, delta, h) in models.items():
        signed = [(y0 + rate*(t-x0) + delta*max(t-x0-h, 0) - measured) / 10000
                  for t, _, measured in rows[1:]]
        absolute = list(map(abs, signed))
        scores[name] = {'MAE_mm': sum(absolute)/len(absolute), 'max_mm': max(absolute),
                        'final_signed_mm': signed[-1]}
    return scores


def verify_summary(summary, blocks):
    names = set(blocks[0]['errors'])
    require(summary.keys() == names, 'every registered summary arm')
    n = sum(block['rows'] for block in blocks)
    for name in names:
        means = [block['errors'][name]['MAE_mm'] for block in blocks]
        expected = summary[name]
        require(expected['block_mean_MAE_mm']*len(blocks) == sum(means) and
                expected['row_mean_MAE_mm']*n ==
                sum(m*blk['rows'] for m, blk in zip(means, blocks, strict=True)) and
                expected['max_mm'] == max(block['errors'][name]['max_mm'] for block in blocks) and
                expected['blocks_beating_constant'] ==
                sum(m < blk['errors']['constant']['MAE_mm'] for m, blk in zip(means, blocks, strict=True)),
                'independent block and row scores')


def verify(p, study):
    breaks = [p['primary_breakpoint_cycles'], *p['sensitivity_breakpoint_cycles']]
    histories = read(p)
    checked = []
    counts = defaultdict(int)
    for test, train, result in zip(p['records'][::-1], p['records'], study['comparisons'], strict=True):
        require((train, test) == (result['train'], result['test']), 'whole specimens separated')
        groups = defaultdict(list)
        for index, (_, rows) in histories[train].items():
            gamma = rows[0][1]
            require(all(row[1] == gamma for row in rows), 'literal training load')
            groups[str(gamma)].append((index, rows))
        require(result['cards'].keys() == groups.keys(), 'every nominal load fitted')
        for load, blocks in groups.items():
            fitted = result['cards'][load]
            require(fitted['training_blocks'] == [i for i, _ in blocks], 'same training blocks')
            fit_check([rows for _, rows in blocks], fitted, breaks)
            counts['train_fits'] += 1 + len(breaks)
        observed = histories[test]
        for (number, (i, rows)), scored in zip(observed.items(), result['blocks'], strict=True):
            start, load, anchor = rows[0]
            require(all(row[1] == load for row in rows), 'literal test load')
            require((scored['block'], scored['load'], scored['start_row'], scored['start_cycle'],
                     scored['anchor_coordinate_mm'], scored['rows'], scored['last_elapsed']) ==
                    (number, load, i, start, Q(anchor, 10000), len(rows)-1, rows[-1][0]-start),
                    'exact recorded target rows and zero-time anchor')
            model = result['cards'][str(load)]
            future = sum(t - start > model['training_last_elapsed'] for t, _, _ in rows[1:])
            require(scored['queries_beyond_training_span'] == future and
                    scored['errors'] == observed_scores(rows, model, breaks), 'literal observations and exact errors')
            for k, n in (('source_rows', len(rows)), ('observed_blocks', 1), ('scored_coordinates', len(rows)-1),
                         ('score_roles', (len(rows)-1)*(2+len(breaks))), ('queries_beyond_training_span', future)):
                counts[k] += n
        verify_summary(result['scores'], result['blocks'])
        checked.extend(result['blocks'])
    ledger = {}
    for row in study['slot_ledger']:
        key = row['record'], row['block_number']
        require(key not in ledger, 'unique source slot')
        ledger[key] = row
        observed = histories[row['record']].get(row['block_number'])
        if observed is None:
            require(row['status'] == 'NOT_OBSERVED' and row['source_rows'] == 0, 'absent plan slot retained')
            counts['absent_blocks'] += 1
        else:
            _, rows = observed
            require(row['status'] == 'OBSERVED' and row['source_rows'] == len(rows) and
                    Q(row['nominal_gamma']) == rows[0][1], 'observed plan slot reconciled')
    require(len(ledger) == p['observed_blocks'] + p['absent_blocks'] and
            all((name, block) in ledger for name, t in histories.items() for block in t), 'complete source slot ledger')
    verify_summary(study['pooled'], checked)
    key = f"split_{p['primary_breakpoint_cycles']}"
    require(study['both_directions_improve'] == all(
        fit['scores'][key]['block_mean_MAE_mm'] < fit['scores']['constant']['block_mean_MAE_mm']
        for fit in study['comparisons']), 'registered main contrast')
    fits = counts.pop('train_fits')
    require(dict(counts) == study['counts'], 'independent denominators')
    return {'status': 'PASS', 'freeze_sha256': study['freeze_sha256'], 'counts': dict(counts),
            'certified_training_optima': fits, 'independently_parsed_source_fields': counts['source_rows']*6}
