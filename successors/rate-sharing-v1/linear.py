"""Exact reconstruction and bounded floating or Decimal basis proposals."""
from decimal import Decimal, localcontext
from fractions import Fraction as Q

import record


def reconstruct(model, variables, rows, objective, basis):
    indexed = {r['row_id']: r for r in rows}
    active_ids, columns = basis['active_row_ids'], basis['basic_variable_ids']
    assert len(active_ids) == len(columns) == len(set(active_ids)) == len(set(columns))
    assert set(columns) <= set(variables)
    chosen = [indexed[key] for key in active_ids]
    matrix = [[r['coefficients'].get(name, Q(0)) for name in columns] for r in chosen]
    x = dict.fromkeys(variables, Q(0))
    x.update(zip(columns, model.solve(matrix, [r['bound'] for r in chosen]), strict=True))
    weights = model.solve(list(map(list, zip(*matrix))), [objective.get(n, Q(0)) for n in columns])
    dual = [{**r, 'weight': y} for r, y in zip(chosen, weights, strict=True) if y]
    assert min(x.values()) >= 0, 'negative basic variable'
    assert all(sum(v*x[n] for n, v in r['coefficients'].items()) <= r['bound'] for r in rows), 'exact primal violation'
    assert all(r['weight'] > 0 for r in dual), 'negative dual weight'
    for name in variables:
        mass = sum(r['weight']*r['coefficients'].get(name, Q(0)) for r in dual)
        assert mass >= objective.get(name, Q(0)), 'exact dual violation'
    assert sum(r['weight']*r['bound'] for r in dual) == sum(c*x[n] for n, c in objective.items()), 'duality gap'
    return x, dual


def propose(simplex, rows, variables, objective, arithmetic, eps, reverse, pivots):
    selected = rows[::-1] if reverse else rows
    A = [[r['coefficients'].get(n, Q(0)) for n in variables] for r in selected]
    b = [r['bound'] for r in selected]
    scaling = max(abs(c) for c in objective.values())
    c = [objective.get(n, Q(0))/scaling for n in variables]
    if arithmetic == 'float':
        engine = simplex.Tableau(A, b, c, float(eps), pivots)
        _, active, basic = engine.solve()
    else:
        assert arithmetic == 'decimal'
        def dec(v):
            q = Q(v)
            return Decimal(q.numerator)/q.denominator
        with localcontext() as ctx:
            ctx.prec = 64
            zero, one = Decimal(0), Decimal(1)
            engine = simplex.Tableau.__new__(simplex.Tableau)
            m, n = len(b), len(c)
            engine.epsilon, engine.maximum_pivots = Decimal(eps), pivots
            engine.m, engine.n, engine.pivots = m, n, 0
            engine.B, engine.N = list(range(n, n+m)), list(range(n))+[-1]
            engine.d = [[dec(v) for v in row]+[-one, dec(rhs)] for row, rhs in zip(A, b, strict=True)]
            engine.d += [[-dec(v) for v in c]+[zero, zero], [zero]*n+[one, zero]]
            _, active, basic = engine.solve()
    return {'pivots': engine.pivots, 'active_row_ids': [selected[i]['row_id'] for i in active],
            'basic_variable_ids': [variables[i] for i in basic]}


def discover(model, simplex, variables, rows, objective, label, p, capture):
    assert len(variables) <= p['max_variables'] and len(rows) <= p['max_constraints']
    target = record.HERE/'results/bases'/(label+'-selection.json')
    attempts = []
    if not capture:
        selection = record.load(target)
        assert selection['objective'] == record.pack(objective)
        attempts = selection['attempts']
        assert 0 < len(attempts) <= len(p['basis_attempts'])
        for i, item in enumerate(attempts):
            path = record.child(record.HERE, item['path'])
            assert path.parent == target.parent and record.sha(path) == item['sha256']
            assert record.load(path)['settings'] == p['basis_attempts'][i]
            assert item['status'] == ('PASS' if i == len(attempts)-1 else 'REFUSED')
        x, dual = reconstruct(model, variables, rows, objective, record.load(path)['basis'])
    else:
        for i, settings in enumerate(p['basis_attempts']):
            path = target.parent/(label+f'-a{i}.json')
            try:
                obj = {'settings': settings, 'basis': propose(simplex, rows, variables, objective, *settings, p['max_pivots'])}
            except (ArithmeticError, ValueError) as e:
                obj = {'settings': settings, 'error': str(e)}
            record.write(path, obj)
            entry = {'path': str(path.relative_to(record.HERE)), 'sha256': record.sha(path)}
            try:
                assert 'basis' in obj, 'basis proposal failed'
                x, dual = reconstruct(model, variables, rows, objective, obj['basis'])
            except (AssertionError, ArithmeticError, KeyError, ValueError) as e:
                attempts.append({**entry, 'status': 'REFUSED', 'reason': str(e)})
            else:
                attempts.append({**entry, 'status': 'PASS'})
                break
        record.write(target, {'objective': objective, 'attempts': attempts})
        assert attempts[-1]['status'] == 'PASS', (label, attempts)
    return x, dual, {'path': str(target.relative_to(record.HERE)), 'sha256': record.sha(target),
                     'attempts': len(attempts), 'refusals': sum(a['status']=='REFUSED' for a in attempts)}
