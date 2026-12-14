"""Build and certify fixed-vector and whole-face rate scaling."""

from fractions import Fraction as Q

from scale_source import HERE, inherited, need, restrict

OBJECTIVE = {'E':Q(-1)}
SCALE = 'scale'


def row_record(row, by_block):
    key = row.get('block_id') or row.get('left_block')
    return by_block[key] if key is not None else None


def fixed_model(layout, rows, by_block, test, rates):
    variables = ['E',SCALE]+[b['variable'] for b in layout['blocks'] if b['record']==test]
    builder = []
    for row in rows:
        if row_record(row,by_block)!=test:
            continue
        a = {k:v for k,v in row['coefficients'].items() if k not in rates}
        alpha = sum(v*rates[k] for k,v in row['coefficients'].items() if k in rates)
        if alpha:
            a[SCALE] = alpha
        builder.append({**row,'coefficients':a})
    return variables,builder


def scaled_face(layout, rows, by_block, train, training_error):
    lifted = []
    for row in rows:
        if row_record(row,by_block)==train:
            fixed = restrict(row,train,training_error,by_block)
            a = dict(fixed['coefficients'])
            if fixed['bound']:
                a[SCALE] = -fixed['bound']
            row = {**row,'coefficients':a,'bound':Q(0)}
        lifted.append(row)
    return layout['variables']+[SCALE],lifted


def solve(model, simplex, linear, problem, label, protocol, capture):
    record = inherited.parent()
    variables,rows = problem
    need(len(variables)<=protocol['max_variables'] and len(rows)<=protocol['max_constraints'],'registered LP dimensions')
    file = HERE/'results/bases'/f'{label}.json'
    if capture:
        attempts = []
        for settings in protocol['basis_attempts']:
            candidate = {'settings':settings}
            try:
                basis = linear.propose(simplex,rows,variables,OBJECTIVE,*settings,protocol['max_pivots'])
                candidate['basis'] = basis
                point,dual = linear.reconstruct(model,variables,rows,OBJECTIVE,basis)
            except (AssertionError,ArithmeticError,KeyError,ValueError) as error:
                attempts.append({**candidate,'status':'REFUSED','reason':str(error)})
            else:
                attempts.append({**candidate,'status':'PASS'})
                break
        record.write(file,{'attempts':attempts})
    else:
        attempts = record.load(file)['attempts']
        need(bool(attempts) and [r['settings'] for r in attempts]==protocol['basis_attempts'][:len(attempts)]
             and all(r['status']=='REFUSED' for r in attempts[:-1]),'kept exact basis provenance')
        if attempts[-1]['status']=='PASS':
            point,dual = linear.reconstruct(model,variables,rows,OBJECTIVE,attempts[-1]['basis'])
    need(attempts[-1]['status']=='PASS',f'no certified rational basis for {label}')
    return {'primal':point,'dual':dual,'optimum_mm':point['E'],'factor':point[SCALE],
            'basis':{'sha256':record.sha(file),'attempts':len(attempts),'refusals':len(attempts)-1}}
