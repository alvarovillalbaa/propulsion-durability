"""Independent source, hull-facet and primal/dual audit; no optimizer import."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import re
import sys
import time
import record


def shape(d, names):
    assert set(d) == set(names.split()), 'record shape'


def decimal(token):
    sign = -1 if token.startswith('-') else 1
    whole, dot, fraction = token.lstrip('+-').partition('.')
    assert whole.isdigit() and (not dot or fraction.isdigit())
    return F(sign * int(whole + fraction), 10 ** len(fraction))


def read_sources():
    manifests, blocks, ledger = [], [], []
    plan = record.load(record.PLAN)['rows']
    for name in record.NAMES:
        path = record.SOURCE / name
        raw = path.read_bytes()
        assert len(raw) <= 1048576 and b'\0' not in raw
        lines = raw.decode('ascii').splitlines()
        header = [x.strip() for x in lines[0].split(';') if x.strip()]
        assert header == ['Cycles, N [cyc]', 'Max applied ERR, Gmax/Gc [-]', 'Load block number [-]',
            'Crack mean location, a [mm]', 'Crack growth rate, da/dN [mm/cyc]',
            'Crack growth rate normalised wrt. CA data, (da/dN_VA)/(da/dN_CA)']
        rows = []
        seen, current = set(), None
        for line in lines[1:]:
            if not line.strip():
                continue
            tokens = re.findall(r'[+-]?\d+(?:\.\d+)?', line)
            assert len(tokens) == 6 and line.split() == tokens
            values = list(map(decimal, tokens))
            n, gamma, b, y, rate, ratio = values
            assert n.denominator == b.denominator == 1 and (y * 10000).denominator == 1
            assert gamma > 0 and b > 0 and (not rows or n > rows[-1][0])
            if b != current:
                assert b not in seen
                seen.add(b)
                current = b
                blocks.append({'block_id': name + ':block:' + str(int(b)), 'record': name,
                    'block_number': int(b), 'gamma': gamma, 'points': []})
            assert blocks[-1]['gamma'] == gamma
            blocks[-1]['points'].append((len(rows), int(n), int(y * 10000)))
            rows.append([int(n), gamma, int(b), y, rate, ratio])
        manifests.append({'record': name, 'raw_sha256': record.sha(path), 'rows': len(rows), 'numeric_cells': 6 * len(rows),
            'numeric_sha256': record.hashlib.sha256(record.encoded(rows)).hexdigest()})
        local = [b for b in blocks if b['record'] == name]
        assert [b['block_number'] for b in local] == list(range(1, len(local) + 1))
        assert all(len(b['points']) >= 2 for b in local)
        for number, gamma, moment, duration in plan:
            found = next((b for b in local if b['block_number'] == number), None)
            assert found is None or found['gamma'] == F(gamma)
            ledger.append({'record': name, 'block_number': number, 'nominal_gamma': str(F(gamma)),
                'status': 'OBSERVED' if found else 'NOT_OBSERVED', 'source_rows': len(found['points']) if found else 0})
    return manifests, blocks, ledger


def layouts(blocks):
    # Only the declared family layout is mirrored; discovery is not reused.
    answer = []
    def add(scope, family, ids, sharing, ordering):
        answer.append({'case_id': scope + ':' + family, 'scope': scope, 'family': family,
            'block_ids': ids, 'sharing': sharing, 'ordering': ordering})
    for b in blocks:
        add(b['block_id'], 'block_free', [b['block_id']], 'block', 'none')
    for name in record.NAMES:
        ids = [b['block_id'] for b in blocks if b['record'] == name]
        add(name, 'block_free', ids, 'block', 'none')
        add(name, 'gamma_shared', ids, 'gamma', 'none')
        add(name, 'gamma_ordered', ids, 'gamma', 'gamma')
    ids = [b['block_id'] for b in blocks]
    add('pooled', 'block_free', ids, 'block', 'none')
    add('pooled', 'record_gamma_shared', ids, 'record_gamma', 'none')
    add('pooled', 'record_gamma_ordered', ids, 'record_gamma', 'record_gamma')
    add('pooled', 'gamma_shared', ids, 'gamma', 'none')
    add('pooled', 'gamma_ordered', ids, 'gamma', 'gamma')
    return answer


def grouping(spec, blocks):
    groups = []
    for b in blocks:
        matches = []
        if spec['sharing'] != 'block':
            matches = [g for g in groups if F(g['gamma']) == b['gamma'] and
                (spec['sharing'] == 'gamma' or g['records'] == [b['record']])]
        if matches:
            g = matches[0]
        else:
            g = {'group_id': 'g' + str(len(groups)), 'block_ids': [], 'gamma': str(b['gamma']), 'records': []}
            groups.append(g)
        g['block_ids'].append(b['block_id'])
        if b['record'] not in g['records']:
            g['records'].append(b['record'])
    relation = [[g['group_id'], h['group_id']] for g in groups for h in groups if g is h or
        spec['ordering'] != 'none' and F(g['gamma']) <= F(h['gamma']) and
        (spec['ordering'] == 'gamma' or g['records'] == h['records'])]
    return groups, relation


def check_hull(block, ids):
    points = {p[0]: p for p in block['points']}
    assert len(ids) >= 2 and len(set(ids)) == len(ids) and all(type(i) is int and i in points for i in ids)
    assert ids[0] == block['points'][0][0]
    def area(a, b, c):
        return (b[1] - a[1]) * (c[2] - a[2]) - (c[1] - a[1]) * (b[2] - a[2])
    if len(ids) == 2:
        assert ids[-1] == block['points'][-1][0]
        assert all(area(points[ids[0]], points[ids[1]], p) == 0 for p in points.values())
        return len(points)
    polygon = [points[i] for i in ids]
    for i, a in enumerate(polygon):
        b, c = polygon[(i + 1) % len(ids)], polygon[(i + 2) % len(ids)]
        assert area(a, b, c) > 0, 'strict counterclockwise facets'
        assert all(area(a, b, p) >= 0 for p in points.values()), 'every source point inside carried hull'
    return len(points) * len(ids)


def pair(ref, blocks, groups):
    shape(ref, 'group_id block_id first_row last_row')
    assert ref['group_id'] in groups and ref['block_id'] in groups[ref['group_id']]['block_ids']
    b = blocks[ref['block_id']]
    points = {p[0]: p for p in b['points']}
    i, j = ref['first_row'], ref['last_row']
    assert type(i) is int and type(j) is int and i < j and i in points and j in points
    a, z = points[i], points[j]
    assert z[1] > a[1]
    return F(z[2] - a[2], 10000), z[1] - a[1]


def check_case(c, spec, blocks, budgets):
    shape(c, 'case_id scope family block_ids sharing ordering groups order minimum_adjustment_mm critical_lower_bound rate_marginals witnesses source_row_roles screens physical_material_law_identified continuity_between_blocks_enforced')
    for k, v in spec.items():
        assert c[k] == v, ('complete case membership', k)
    groups, order = grouping(spec, blocks)
    assert c['groups'] == groups and c['order'] == order
    local = {b['block_id']: b for b in blocks}
    gs = {g['group_id']: g for g in groups}
    relation = set(map(tuple, order))
    E = F(c['minimum_adjustment_mm'])
    assert E >= 0 and c['physical_material_law_identified'] is False and c['continuity_between_blocks_enforced'] is False
    dual = c['critical_lower_bound']
    shape(dual, 'kind lower_source upper_source required_adjustment_mm')
    assert F(dual['required_adjustment_mm']) == E
    if E == 0:
        assert dual == {'kind': 'ZERO_LOWER', 'lower_source': None, 'upper_source': None, 'required_adjustment_mm': '0'} or dual == record.pack({'kind': 'ZERO_LOWER', 'lower_source': None, 'upper_source': None, 'required_adjustment_mm': F(0)})
    else:
        aq, dq = pair(dual['upper_source'], local, gs)
        if dual['kind'] == 'UPPER_NONNEGATIVE':
            assert dual['lower_source'] is None and E == -aq / 2
        else:
            assert dual['kind'] == 'ORDERED_PAIR'
            ap, dp = pair(dual['lower_source'], local, gs)
            assert (dual['lower_source']['group_id'], dual['upper_source']['group_id']) in relation
            assert E == (ap * dq - aq * dp) / (2 * (dp + dq)), 'global source-pair dual lower'
    rates = c['rate_marginals']
    assert len(rates) == len(groups)
    for r, g in zip(rates, groups, strict=True):
        shape(r, 'group_id minimum_rate_mm_cycle maximum_rate_mm_cycle minimum_support maximum_support')
        gid = g['group_id']
        assert r['group_id'] == gid
        small, large = F(r['minimum_rate_mm_cycle']), F(r['maximum_rate_mm_cycle'])
        assert 0 <= small <= large
        if r['minimum_support'] is None:
            assert small == 0
        else:
            ref = r['minimum_support']
            ap, dp = pair(ref, local, gs)
            assert (ref['group_id'], gid) in relation and small == (ap - 2 * E) / dp
        ref = r['maximum_support']
        ap, dp = pair(ref, local, gs)
        assert (gid, ref['group_id']) in relation and large == (ap + 2 * E) / dp
    mapping = {bid: g['group_id'] for g in groups for bid in g['block_ids']}
    assert len(c['witnesses']) == 2
    checked = 0
    for w, label, key in zip(c['witnesses'], ['least', 'greatest'], ['minimum_rate_mm_cycle', 'maximum_rate_mm_cycle'], strict=True):
        shape(w, 'kind rates_mm_cycle blocks')
        assert w['kind'] == label and w['rates_mm_cycle'] == {r['group_id']: r[key] for r in rates}
        vector = {g: F(v) for g, v in w['rates_mm_cycle'].items()}
        assert all(vector[a] <= vector[b] for a, b in order)
        assert len(w['blocks']) == len(blocks)
        for b, card in zip(blocks, w['blocks'], strict=True):
            shape(card, 'block_id group_id origin_N intercept_mm intercept_interval_mm minimum_shifted_source_row maximum_shifted_source_row maximum_residual_mm worst_source_row source_points')
            gid = mapping[b['block_id']]
            origin = b['points'][0][1]
            assert card['block_id'] == b['block_id'] and card['group_id'] == gid and card['origin_N'] == origin
            assert card['source_points'] == len(b['points'])
            beta, v = F(card['intercept_mm']), vector[gid]
            transformed = [(F(y, 10000) - v * (n - origin), i) for i, n, y in b['points']]
            low, li = min(transformed, key=lambda p: p[0])
            high, hi = max(transformed, key=lambda p: p[0])
            assert beta == (low + high) / 2 and list(map(F, card['intercept_interval_mm'])) == [high - E, low + E]
            assert high - E <= beta <= low + E
            assert card['minimum_shifted_source_row'] == li and card['maximum_shifted_source_row'] == hi
            error, worst = max(((abs(value - beta), i) for value, i in transformed), key=lambda p: p[0])
            assert error == F(card['maximum_residual_mm']) <= E and card['worst_source_row'] == worst
            checked += len(transformed)
    assert c['source_row_roles'] == checked // 2
    assert c['screens'] == [{'allowance_mm': text, 'compatible': F(text) >= E} for text in budgets]
    return checked, len(rates)


def independent_process():
    forbidden = {record.HERE / 'kernel.py', record.HERE / 'sources.py', record.HERE / 'study.py',
        record.OWNER / 'successors/delamination-block-v1/block_model.py'}
    assert all(not getattr(m, '__file__', None) or Path(m.__file__).resolve() not in forbidden for m in list(sys.modules.values()))


def verify(d, p):
    independent_process()
    began = time.monotonic()
    shape(d, 'status version source_manifest plan_sha256 slot_ledger block_hulls cases contrasts counts limits optimizer_uses_floating_search old_parent_outcomes_recomputed')
    assert d['status'] == 'PASS' and d['version'] == record.VERSION and d['limits'] == p['limits']
    assert d['optimizer_uses_floating_search'] is False and d['old_parent_outcomes_recomputed'] is False
    manifests, blocks, ledger = read_sources()
    assert d['source_manifest'] == manifests and d['slot_ledger'] == ledger and d['plan_sha256'] == record.sha(record.PLAN)
    assert set(d['block_hulls']) == {b['block_id'] for b in blocks}
    facets = sum(check_hull(b, d['block_hulls'][b['block_id']]) for b in blocks)
    pair_count = sum(len(v) * (len(v) - 1) // 2 for v in d['block_hulls'].values())
    assert pair_count <= p['resources']['maximum_hull_pair_constraints']
    specs = layouts(blocks)
    assert len(d['cases']) == len(specs)
    by_block = {b['block_id']: b for b in blocks}
    checked = marginals = 0
    for c, spec in zip(d['cases'], specs, strict=True):
        rows, rates = check_case(c, spec, [by_block[bid] for bid in spec['block_ids']], p['screens_mm'])
        checked += rows
        marginals += rates
        assert time.monotonic() - began < p['resources']['phase_wall_seconds']
    edges = []
    for name in record.NAMES:
        edges.extend([(name + ':block_free', name + ':gamma_shared'), (name + ':gamma_shared', name + ':gamma_ordered')])
    edges += [('pooled:block_free', 'pooled:record_gamma_shared'), ('pooled:record_gamma_shared', 'pooled:record_gamma_ordered'),
        ('pooled:record_gamma_shared', 'pooled:gamma_shared'), ('pooled:record_gamma_ordered', 'pooled:gamma_ordered'), ('pooled:gamma_shared', 'pooled:gamma_ordered')]
    by_case = {c['case_id']: c for c in d['cases']}
    contrasts = []
    for relaxed, restricted in edges:
        gap = F(by_case[restricted]['minimum_adjustment_mm']) - F(by_case[relaxed]['minimum_adjustment_mm'])
        assert gap >= 0
        contrasts.append({'relaxed_case': relaxed, 'restricted_case': restricted, 'extra_adjustment_mm': str(gap), 'strict_increase': gap > 0})
    assert d['contrasts'] == contrasts
    cases = d['cases']
    expected = {'records': len(manifests), 'source_rows': sum(m['rows'] for m in manifests), 'source_numeric_cells': sum(m['numeric_cells'] for m in manifests),
        'observed_blocks': len(blocks), 'planned_slots': len(ledger), 'absent_slots': sum(l['status'] == 'NOT_OBSERVED' for l in ledger),
        'cases': len(cases), 'case_source_row_roles': checked // 2, 'witness_source_checks': checked,
        'hull_vertex_roles': sum(map(len, d['block_hulls'].values())), 'hull_pair_constraints': pair_count,
        'rate_marginals': marginals, 'dual_certificates': len(cases), 'positive_adjustment_cases': sum(F(c['minimum_adjustment_mm']) > 0 for c in cases),
        'screens': sum(len(c['screens']) for c in cases), 'compatible_screens': sum(s['compatible'] for c in cases for s in c['screens']),
        'excluded_screens': sum(not s['compatible'] for c in cases for s in c['screens']), 'nested_contrasts': len(contrasts),
        'strict_extra_allowance_contrasts': sum(c['strict_increase'] for c in contrasts)}
    assert d['counts'] == expected
    assert (len(manifests), expected['source_rows'], expected['source_numeric_cells'], len(blocks), len(ledger), expected['absent_slots'],
        len(cases), checked // 2, checked, expected['screens'], len(contrasts)) == (2, 16777, 100662, 46, 52, 6, 57, 150993, 301986, 285, 9)
    return {'status': 'PASS', 'version': record.VERSION, 'study_sha256': record.hashlib.sha256(record.encoded(d)).hexdigest(),
        'counts': expected, 'independent_source_numeric_cells': 100662, 'hull_facet_source_checks': facets,
        'primal_source_residual_checks': checked, 'sharp_marginal_bound_checks': 2 * marginals,
        'global_optimum_primal_dual_cases': len(cases), 'primary_parser_or_optimizer_imported': False,
        'optimizer_repeated': False, 'shared_exact_fraction_library': True, 'physical_material_law_identified': False,
        'operating_authority': 'none'}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    a = cli.parse_args()
    p = record.checked(a.freeze_sha256)
    assert record.sha(record.HERE / 'results/study.json') == a.study_sha256
    if a.mode == 'capture':
        record.write(record.HERE / 'results/first-audit-attempt.json', {'freeze_sha256': a.freeze_sha256, 'study_sha256': a.study_sha256, 'preserve_on_failure': True})
    d = verify(record.load(record.HERE / 'results/study.json'), p)
    path = record.HERE / 'results/audit.json'
    if a.mode == 'capture':
        record.write(path, d)
    else:
        assert record.sha(path) == a.audit_sha256 and path.read_bytes() == record.encoded(d)
    print(json.dumps({'status': 'PASS', 'audit_sha256': record.sha(path), 'counts': d['counts']}))
