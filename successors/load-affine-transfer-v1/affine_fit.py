"""Transform the target rows and certify the optimum over the training face."""

from fractions import Fraction as Q

from affine_source import HERE, OBJECTIVE, Q_LOW, SCALE, inherited, need, scaled_face


def model_rows(layout,rows,by_block,train,test,train_error):
    variables,lifted = scaled_face(layout,rows,by_block,train,train_error)
    rates = [g['variable'] for g in layout['groups']]
    first = rates[0]
    regional = []
    for row in lifted:
        block = row.get('block_id') or row.get('left_block')
        if block is not None and by_block[block]==test:
            coefficients = dict(row['coefficients'])
            total = sum(coefficients.get(name,Q(0)) for name in rates)
            if total:
                coefficients[first] = coefficients.get(first,Q(0))-total
                coefficients[Q_LOW] = total
            row = {**row,'coefficients':{n:v for n,v in coefficients.items() if v}}
        regional.append(row)
    return variables+[Q_LOW],regional


def solve(model,simplex,kernel,problem,label,p,capture):
    variables,rows = problem
    need(len(variables)<=p['max_variables'] and len(rows)<=p['max_constraints'],'registered matrix size')
    record = inherited.parent()
    file = HERE/'results/bases'/f'{label}.json'
    if capture:
        attempts = []
        for settings in p['basis_attempts']:
            candidate = {'settings':settings}
            try:
                basis = kernel.propose(simplex,rows,variables,OBJECTIVE,*settings,p['max_pivots'])
                candidate['basis'] = basis
                point,dual = kernel.reconstruct(model,variables,rows,OBJECTIVE,basis)
            except (AssertionError,ArithmeticError,KeyError,ValueError) as error:
                attempts.append({**candidate,'status':'REFUSED','reason':str(error)})
            else:
                attempts.append({**candidate,'status':'PASS'})
                break
        record.write(file,{'attempts':attempts})
    else:
        attempts = record.load(file)['attempts']
        need(attempts and [a['settings'] for a in attempts]==p['basis_attempts'][:len(attempts)] and
             all(a['status']=='REFUSED' for a in attempts[:-1]),'retained candidate provenance')
        if attempts[-1]['status']=='PASS':
            point,dual = kernel.reconstruct(model,variables,rows,OBJECTIVE,attempts[-1]['basis'])
    need(attempts[-1]['status']=='PASS',f'no certified rational basis for {label}')
    return {'primal':point,'dual':dual,'optimum_mm':point['E'],'factor':point[SCALE],
            'basis':{'sha256':record.sha(file),'attempts':len(attempts),'refusals':len(attempts)-1}}


def counts(cases):
    return {'source_roles':len(cases),
            'equal_to_target_own_optimum':sum(Q(r['fit']['optimum_mm'])==Q(r['test_own_optimum_mm']) for r in cases),
            'improved_over_multiplier':sum(Q(r['fit']['optimum_mm'])<Q(r['multiplicative_optimum_mm']) for r in cases),
            'zero_factor_optimal_witnesses':sum(Q(r['fit']['factor'])==0 for r in cases),
            'basis_attempts':sum(r['fit']['basis']['attempts'] for r in cases),
            'basis_refusals':sum(r['fit']['basis']['refusals'] for r in cases)}
