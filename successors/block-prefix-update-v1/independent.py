"""Reparse raw coordinates and independently certify forecast updates."""

from fractions import Fraction as Q
from pathlib import Path
import sys

INTAKE = Path(__file__).resolve().parents[1] / 'delamination-block-v1'
sys.path.insert(0, str(INTAKE))
from block_audit import parse
sys.path.pop(0)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def coordinates(protocol):
    out = {}
    rows_total = 0
    for file in protocol['records']:
        rows, windows = parse((INTAKE / 'source' / file).read_bytes())
        rows_total += len(rows)
        out[file] = [(a, rows[a:b]) for a, b in windows]
    return out, rows_total


def checked_block(pairs, window, card, cutoff, switch):
    n0, _, _, x0, _, _ = pairs[0]
    prefix = [row for row in pairs[1:] if row[0] <= n0 + cutoff]
    count = len(pairs) - 1 - len(prefix)
    check((len(prefix), count) == (window['prefix_rows'], window['scored_rows']), 'causal scoring membership')
    expected = 'no_prefix_observation' if not prefix else ('no_later_coordinate' if not count else 'scored')
    check(window['status'] == expected, 'same refusal or scored role')
    if expected != 'scored':
        check('errors' not in window, 'no metrics without matched data')
        return
    first, second = map(Q, card['transients'][f'split_{switch}']['rates'])

    def transferred(n):
        t = n - n0
        return first*t + (second - first)*max(t - switch, 0)

    slope, gain = window['prefix_local_rate_mm_per_cycle'] * 10000, window['prefix_gain']
    grad_s = grad_g = norm = Q(0)
    for n, _, _, x, _, _ in prefix:
        t, f, delta = n-n0, transferred(n), x-x0
        grad_s += t * (slope*t - delta)
        grad_g += f * (gain*f - delta)
        norm += f*f
    check(slope >= 0 and grad_s >= 0 and slope * grad_s == 0, 'prefix slope optimum')
    check(gain >= 0 and grad_g >= 0 and gain * grad_g == 0 and
          window['gain_identifiable'] == bool(norm) and (norm or gain == 1), 'prefix gain optimum or explicit fallback')
    last, _, _, anchor, _, _ = prefix[-1]
    check(window['update_elapsed'] == last-n0 and window['reanchor_increment_mm'] == Q(anchor-x0, 10000),
          'same observed update anchor')
    past_support = 0
    expected_errors = {name: [] for name in window['errors']}
    for n, _, _, x, _, _ in pairs[-count:]:
        f, change = transferred(n), transferred(n)-transferred(last)
        predictions = {'origin_forecast': x0 + f, 'persistence': anchor, 'reanchored': anchor + change,
                       'local_linear': anchor + (n-last)*slope, 'gain_update': anchor + gain*change,
                       'half_gain_update': anchor + (change+gain*change)/2}
        for name, estimate in predictions.items():
            expected_errors[name].append(Q(estimate-x, 10000))
        past_support += n-n0 > card['training_last_elapsed']
    check(past_support == window['beyond_training_span'], 'same extrapolation roles')
    for name, series in expected_errors.items():
        actual = window['errors'][name]
        absolute = list(map(abs, series))
        check((sum(absolute)/count, max(absolute), series[-1]) ==
              (actual['MAE_mm'], actual['max_mm'], actual['final_signed_mm']), 'complete per-block forecast metrics')


def check_summary(rows, report, arms):
    selected = [row for row in rows if row['status'] == 'scored']
    if not selected:
        check(not report, 'empty summary on empty support')
        return
    count = len(selected)
    queried = sum(b['scored_rows'] for b in selected)
    check(set(report) == set(arms), 'complete forecasting arms')
    for name in arms:
        cells = [b['errors'][name] for b in selected]
        rates = [r['MAE_mm'] for r in cells]
        weights = [Q(b['scored_rows'], queried) for b in selected]
        expected = {'row_mean_MAE_mm': sum(a*w for a, w in zip(rates, weights, strict=True)),
                    'block_mean_MAE_mm': sum(rates)/count,
                    'maximum_abs_mm': max(r['max_mm'] for r in cells),
                    'blocks_beating_reanchored': sum(y < b['errors']['reanchored']['MAE_mm']
                                                    for y, b in zip(rates, selected, strict=True))}
        check(report[name] == expected, 'same matchup summary')


def verify(p, parent, result):
    histories, rows = coordinates(p)
    cutoffs = [p['primary_cutoff_cycles'], *p['sensitivity_cutoffs_cycles']]
    original_roles = [(heldout, cutoff) for heldout in parent['comparisons'] for cutoff in cutoffs]
    by_cutoff = {cutoff: [] for cutoff in cutoffs}
    eligible, excluded, points = 0, 0, 0
    for window, (heldout, cutoff) in zip(result['windows'], original_roles, strict=True):
        test = heldout['test']
        check([window['test'], window['train'], window['cutoff_cycles']] ==
              [test, heldout['train'], cutoff], 'matched whole-specimen cutoff role')
        for (first_row, source_rows), block in zip(histories[test], window['blocks'], strict=True):
            number, load = block['block'], block['load']
            check(block['first_row'] == first_row and all(r[2] == number and r[1] == load for r in source_rows),
                  'same raw block identity')
            checked_block(source_rows, block, heldout['cards'][str(load)], cutoff, p['parent_breakpoint_cycles'])
            if block['status'] == 'scored':
                eligible += 1
                points += block['scored_rows']
            else:
                excluded += 1
        by_cutoff[cutoff].extend(window['blocks'])
        check_summary(window['blocks'], window['summary'], p['arms'])
    for agg, cutoff in zip(result['pooled'], cutoffs, strict=True):
        blocks = by_cutoff[cutoff]
        check(agg['cutoff_cycles'] == cutoff and agg['admitted_blocks'] == sum(b['status'] == 'scored' for b in blocks),
              'pooled matched block count')
        check_summary(blocks, agg['summary'], p['arms'])
    check(result['slot_ledger'] == parent['slot_ledger'], 'all missing and censored slots retained')
    counts = {'source_rows': rows, 'observed_blocks': sum(map(len, histories.values())),
              'absent_blocks': sum(r['status'] == 'NOT_OBSERVED' for r in result['slot_ledger']),
              'cutoff_block_roles': eligible+excluded, 'admitted_roles': eligible, 'excluded_roles': excluded,
              'cutoff_coordinate_roles': points, 'score_roles': points * len(p['arms'])}
    check(result['counts'] == counts, 'complete verified ledgers')
    return {'status': 'PASS', 'freeze_sha256': result['freeze_sha256'], 'counts': counts,
            'literal_fields_reopened': 6*rows, 'exact_prefix_optimality_roles': 2*eligible}
