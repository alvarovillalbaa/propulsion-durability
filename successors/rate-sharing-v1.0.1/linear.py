"""Exact reconstruction and bounded floating or Decimal basis proposals."""
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from math import fsum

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


def warm_proposal(simplex, previous, c, eps, maximum_pivots):
    """Change only the objective in a previously feasible numerical basis."""
    engine = simplex.Tableau.__new__(simplex.Tableau)
    m, n = previous.m, previous.n
    engine.m, engine.n, engine.pivots = m, n, 0
    engine.epsilon, engine.maximum_pivots = float(eps), maximum_pivots
    engine.B, engine.N = previous.B[:], previous.N[:]
    engine.d = [row[:] for row in previous.d]
    costs = [float(x) for x in c]
    terms = [(i, costs[k]) for i, k in enumerate(engine.B) if 0 <= k < n and costs[k]]
    for j in range(n+2):
        v = engine.N[j] if j <= n else -1
        engine.d[m][j] = fsum(w*engine.d[i][j] for i, w in terms)-(costs[v] if 0 <= v < n else 0.0)
    if not engine.phase(2):
        raise ValueError('warm numerical objective unbounded')
    return engine, [v-n for v in engine.N if n <= v < n+m], [v for v in engine.B if 0 <= v < n]


def propose(simplex, rows, variables, objective, arithmetic, eps, reverse, pivots, previous=None, accepted=None):
    assert arithmetic in ('float', 'decimal', 'warm_or_float')
    selected = rows[::-1] if reverse else rows
    scaling = max(abs(c) for c in objective.values())
    c = [objective.get(n, Q(0))/scaling for n in variables]
    if arithmetic == 'warm_or_float' and previous is not None:
        engine, active, basic = warm_proposal(simplex, previous, c, eps, pivots)
        method = 'warm'
    else:
        A = [[r['coefficients'].get(n, Q(0)) for n in variables] for r in selected]
        b = [r['bound'] for r in selected]
        method = 'decimal' if arithmetic == 'decimal' else 'float'
        if method == 'float':
            engine = simplex.Tableau(A, b, c, float(eps), pivots)
            _, active, basic = engine.solve()
        else:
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
    if accepted is not None and method != 'decimal' and not reverse:
        accepted.append(engine)
    return {'pivots': engine.pivots, 'method': method, 'active_row_ids': [selected[i]['row_id'] for i in active],
            'basic_variable_ids': [variables[i] for i in basic]}


def discover(model, simplex, variables, rows, objective, label, p, capture, cache):
    assert len(variables) <= p['max_variables'] and len(rows) <= p['max_constraints']
    relative = 'results/bases/'+label+'-selection.json'
    origin = 'original' if (record.FIRST_CAPTURE/relative).is_file() else 'successor'
    stage = record.basis_stage(origin)
    target = stage/relative
    settings_list = record.load(stage/'protocol.json')['basis_attempts'] if origin == 'original' else p['basis_attempts']
    attempts = []
    if origin == 'original' or not capture:
        selection = record.load(target)
        assert selection['objective'] == record.pack(objective)
        attempts = selection['attempts']
        assert 0 < len(attempts) <= len(settings_list)
        for i, item in enumerate(attempts):
            path = record.child(stage, item['path'])
            assert path.parent == target.parent and record.sha(path) == item['sha256']
            assert record.load(path)['settings'] == settings_list[i]
            assert item['status'] == ('PASS' if i == len(attempts)-1 else 'REFUSED')
        x, dual = reconstruct(model, variables, rows, objective, record.load(path)['basis'])
    else:
        for i, settings in enumerate(settings_list):
            path = target.parent/(label+f'-a{i}.json')
            accepted = []
            previous = cache.get(len(rows))
            try:
                obj = {'settings': settings,
                       'basis': propose(simplex, rows, variables, objective, *settings, p['max_pivots'], previous, accepted)}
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
                if accepted:
                    cache[len(rows)] = accepted[0]
                break
        record.write(target, {'objective': objective, 'attempts': attempts})
        assert attempts[-1]['status'] == 'PASS', (label, attempts)
    return x, dual, {'origin': origin, 'path': relative, 'sha256': record.sha(target),
                     'attempts': len(attempts), 'refusals': sum(a['status']=='REFUSED' for a in attempts)}
