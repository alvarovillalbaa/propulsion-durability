"""Pinned primary source parser and complete case layout."""
from fractions import Fraction as F
import importlib.util
import record


def cohort():
    path = record.OWNER / 'successors/delamination-block-v1/block_model.py'
    spec = importlib.util.spec_from_file_location('_law_old_primary_source', path)
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    result, blocks = [], []
    plan = record.load(record.PLAN)['rows']
    ledger = []
    for name in record.NAMES:
        raw = record.SOURCE / name
        rows = parser.parse(raw.read_bytes())
        groups = list(parser.blocks(rows))
        assert [rows[a][2] for a, b in groups] == list(range(1, len(groups) + 1))
        result.append({'record': name, 'raw_sha256': record.sha(raw), 'rows': len(rows), 'numeric_cells': 6 * len(rows),
            'numeric_sha256': record.hashlib.sha256(record.encoded([[n, g, b, F(y, 10000), v, q] for n, g, b, y, v, q in rows])).hexdigest()})
        for a, z in groups:
            gamma, number = rows[a][1:3]
            assert all(r[1] == gamma for r in rows[a:z]) and gamma == F(plan[number - 1][1])
            assert z - a >= 2
            blocks.append({'block_id': name + ':block:' + str(number), 'record': name, 'block_number': number,
                'gamma': gamma, 'points': [(i, rows[i][0], rows[i][3]) for i in range(a, z)]})
        for number, gamma, moment, duration in plan:
            seen = next((b for b in blocks if b['record'] == name and b['block_number'] == number), None)
            ledger.append({'record': name, 'block_number': number, 'nominal_gamma': str(F(gamma)),
                'status': 'OBSERVED' if seen else 'NOT_OBSERVED', 'source_rows': len(seen['points']) if seen else 0})
    return result, blocks, ledger


def specifications(blocks):
    specs = [{'case_id': b['block_id'] + ':block_free', 'scope': b['block_id'], 'family': 'block_free',
        'block_ids': [b['block_id']], 'sharing': 'block', 'ordering': 'none'} for b in blocks]
    for name in record.NAMES:
        ids = [b['block_id'] for b in blocks if b['record'] == name]
        for family, sharing, ordering in [('block_free', 'block', 'none'), ('gamma_shared', 'gamma', 'none'), ('gamma_ordered', 'gamma', 'gamma')]:
            specs.append({'case_id': name + ':' + family, 'scope': name, 'family': family, 'block_ids': ids,
                'sharing': sharing, 'ordering': ordering})
    ids = [b['block_id'] for b in blocks]
    for family, sharing, ordering in [('block_free', 'block', 'none'), ('record_gamma_shared', 'record_gamma', 'none'),
            ('record_gamma_ordered', 'record_gamma', 'record_gamma'), ('gamma_shared', 'gamma', 'none'), ('gamma_ordered', 'gamma', 'gamma')]:
        specs.append({'case_id': 'pooled:' + family, 'scope': 'pooled', 'family': family, 'block_ids': ids,
            'sharing': sharing, 'ordering': ordering})
    return specs


def grouping(spec, blocks):
    groups, lookup = [], {}
    for b in blocks:
        key = b['block_id'] if spec['sharing'] == 'block' else (b['record'], b['gamma']) if spec['sharing'] == 'record_gamma' else b['gamma']
        if key not in lookup:
            lookup[key] = len(groups)
            groups.append({'group_id': 'g' + str(len(groups)), 'block_ids': [], 'gamma': str(b['gamma']), 'records': []})
        g = groups[lookup[key]]
        g['block_ids'].append(b['block_id'])
        if b['record'] not in g['records']:
            g['records'].append(b['record'])
    order = []
    for g in groups:
        for h in groups:
            if g == h or (spec['ordering'] != 'none' and F(g['gamma']) <= F(h['gamma']) and
                    (spec['ordering'] == 'gamma' or g['records'] == h['records'])):
                order.append([g['group_id'], h['group_id']])
    return groups, order


def comparisons():
    edges = []
    for name in record.NAMES:
        edges += [[name + ':block_free', name + ':gamma_shared'], [name + ':gamma_shared', name + ':gamma_ordered']]
    edges += [['pooled:block_free', 'pooled:record_gamma_shared'], ['pooled:record_gamma_shared', 'pooled:record_gamma_ordered'],
        ['pooled:record_gamma_shared', 'pooled:gamma_shared'], ['pooled:record_gamma_ordered', 'pooled:gamma_ordered'], ['pooled:gamma_shared', 'pooled:gamma_ordered']]
    return edges
