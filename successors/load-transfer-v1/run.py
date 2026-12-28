"""Capture or exactly replay the matched cross-specimen transfer study."""

import argparse
from fractions import Fraction as Q
import json

from source import HERE, checked, inputs, parent, sha
from verify_transfer import rates_in, verify


def study(p, pin, capture):
    from transfer import discover, frozen_alignment, restrict, shape_rows, trim

    names,single,manifest,ledger,blocks,spec = inputs(p)
    old = parent()
    model,simplex = [old.margin.ancestor(n) for n in ('model','simplex')]
    with old.margin.open_record.old_modules() as shared:
        hulls = shared.parent()['block_hulls']
    layout,rows = model.row_list(spec,blocks,hulls)
    by_block = {b['block_id']:b['record'] for b in blocks}
    scopes = {name:[b for b in blocks if b['record']==name] for name in names}
    scope_count = sum(len(b['points']) for b in blocks)
    if scope_count!=p['cohort']['source_rows'] or len(blocks)!=p['cohort']['observed_blocks'] or len(ledger)!=p['cohort']['planned_slots']:
        raise ValueError('registered source denominator')
    cases = []
    for m,margin in enumerate(p['margins']):
        trimmed = list(trim(rows,Q(margin)))
        for family in p['shapes']:
            reused = trimmed+list(shape_rows(layout,family))
            for i,train in enumerate(names):
                test = names[1-i]
                fit = single[margin,family,train]
                a = Q(fit['minimum_mm'])
                b = Q(single[margin,family,test]['minimum_mm'])
                face = [restrict(row,train,a,by_block) for row in reused]
                ident = f'm{m}-{family}-s{i}'
                x,dual,basis = discover(model,simplex,layout['variables'],face,ident,p,capture)
                rates = rates_in(fit)
                frozen = frozen_alignment(scopes[test],rates,Q(margin))
                if not b<=x['E']<=frozen['minimum_mm']:
                    raise ValueError('expected exact fit hierarchy')
                cases.append({'case_id':ident,'margin':margin,'shape':family,'train':train,'test':test,
                              'training_optimum_mm':a,'test_own_optimum_mm':b,'best_tie_test_mm':x['E'],
                              'frozen':{**frozen,'rates_mm_per_1000':{str(g):v for g,v in rates.items()}},
                              'primal':x,'dual':dual,'basis':basis})
    if len(cases)!=p['expected_cases']:
        raise ValueError('incomplete transfer matrix')
    counts = {'source_rows':scope_count,'roles':len(cases),
              'positive_best_tie_penalties':sum(c['best_tie_test_mm']>c['test_own_optimum_mm'] for c in cases),
              'basis_attempts':sum(c['basis']['attempts'] for c in cases),
              'basis_refusals':sum(c['basis']['refusals'] for c in cases)}
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'counts':counts,'source_manifest':manifest,
            'slot_ledger':ledger,'shared_layout':layout,'cases':cases,'new_measurements':0,'physical_validation':False}


def artifact(path,obj,capture):
    old = parent()
    if capture:
        old.write(path,obj)
    elif path.read_bytes()!=old.encoded(obj):
        raise ValueError(f'exact replay differs: {path.name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('capture','replay'))
    parser.add_argument('--freeze-sha256',required=True)
    args = parser.parse_args()
    p = checked(args.freeze_sha256)
    capture = args.mode=='capture'
    out = HERE/'results'
    if capture:
        out.mkdir()
        artifact(out/'first-attempt.json',{'freeze_sha256':args.freeze_sha256,'preserve_on_failure':True},True)
    r = study(p,args.freeze_sha256,capture)
    artifact(out/'study.json',r,capture)
    audit = verify(p,parent().load(out/'study.json'))
    artifact(out/'audit.json',audit,capture)
    print(json.dumps({'status':'PASS','counts':r['counts'],'scientific_sha256':
                      {k:sha(out/f'{k}.json') for k in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
