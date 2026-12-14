"""Capture or exactly replay the common rate-scale transfer study."""

import argparse
from fractions import Fraction as Q
import json

from scale_audit import verify
from scale_fit import fixed_model, scaled_face, solve
from scale_source import HERE, OWNER, inherited, need, rates_in, reopen, shape_rows, trim


def study(protocol,pin,capture):
    accepted,single,manifest,ledger,blocks,spec = reopen(protocol)
    record = inherited.parent()
    model,simplex = (record.margin.ancestor(k) for k in ('model','simplex'))
    linear = record.module('_load_scale_linear',record.PRIOR_KERNEL/'linear.py')
    with record.margin.open_record.old_modules() as shared:
        hulls = shared.parent()['block_hulls']
    layout,rows = model.row_list(spec,blocks,hulls)
    need(record.pack(layout)==accepted['shared_layout'],'same eight load levels and timing roles')
    by_block = {b['block_id']:b['record'] for b in blocks}
    trimmed = {}
    cases = []
    for old in accepted['cases']:
        m,f,train,test = (old[k] for k in ('margin','shape','train','test'))
        if m not in trimmed:
            trimmed[m] = list(trim(rows,Q(m)))
        train_fit = single[m,f,train]
        a,b = Q(train_fit['minimum_mm']),Q(single[m,f,test]['minimum_mm'])
        need(a==Q(old['training_optimum_mm']) and b==Q(old['test_own_optimum_mm']),'same accepted optima')
        nomenclature = rates_in(train_fit)
        rates = {g['variable']:nomenclature[Q(g['gamma'])] for g in layout['groups']}
        zero = [Q(y,10000) for bk in blocks if bk['record']==test for _,_,y in bk['points']]
        zero_error = (max(zero)-min(zero))/2
        tag = old['case_id']
        frozen = solve(model,simplex,linear,fixed_model(layout,trimmed[m],by_block,test,rates),
                       tag+'-fixed',protocol,capture)
        shaped = trimmed[m]+list(shape_rows(layout,f))
        face = solve(model,simplex,linear,scaled_face(layout,shaped,by_block,train,a),
                     tag+'-face',protocol,capture)
        raw = Q(old['frozen']['minimum_mm'])
        best_tie = Q(old['best_tie_test_mm'])
        need(zero_error>raw and frozen['factor']>0 and face['factor']>0,'positive factors at optimality')
        need(b<=face['optimum_mm']<=frozen['optimum_mm']<=raw and face['optimum_mm']<=best_tie,
             'nested transfer and independent-fit hierarchy')
        cases.append({**{k:old[k] for k in ('case_id','margin','shape','train','test')},
                      'training_optimum_mm':a,'test_own_optimum_mm':b,'zero_rate_minimum_mm':zero_error,
                      'frozen_unscaled_mm':raw,'best_tie_unscaled_mm':best_tie,
                      'frozen_training_rates':frozen,'any_training_optimal_rates':face})
    fits = [item[k] for item in cases for k in protocol['scale_models']]
    counts = {'source_roles':len(cases),'certified_scale_fits':len(fits),
              'positive_penalties_after_fixed_scale':sum(c['frozen_training_rates']['optimum_mm']>c['test_own_optimum_mm'] for c in cases),
              'positive_penalties_after_best_tie_scale':sum(c['any_training_optimal_rates']['optimum_mm']>c['test_own_optimum_mm'] for c in cases),
              'basis_attempts':sum(r['basis']['attempts'] for r in fits),
              'basis_refusals':sum(r['basis']['refusals'] for r in fits)}
    return {'status':'PASS','version':protocol['version'],'freeze_sha256':pin,'counts':counts,
            'source_manifest':manifest,'slot_ledger':ledger,'cases':cases,
            'new_measurements':0,'physical_validation':False,'operating_authority':'none'}


def artifact(path,value,capture):
    record = inherited.parent()
    if capture:
        record.write(path,value)
    else:
        need(record.encoded(value)==path.read_bytes(),f'exact replay {path.name}')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    args = cli.parse_args()
    record = inherited.parent()
    freeze = HERE/'freeze.json'
    need(record.sha(freeze)==args.freeze_sha256,'externally pinned run')
    frozen,p = (record.load(HERE/f'{name}.json') for name in ('freeze','protocol'))
    need(frozen['version']==p['version'] and frozen['before_first_complete_matrix'] and
         frozen['source_files_sha256']==p['source_files_sha256'],'same registered design')
    for base, mapping in ((HERE,frozen['files_sha256']),(OWNER,frozen['source_files_sha256'])):
        for name,digest in mapping.items():
            need(record.sha(record.child(base,name))==digest,f'pinned artifact {name}')
    first = args.mode=='capture'
    out = HERE/'results'
    if first:
        out.mkdir()
        artifact(out/'first-attempt.json',{'freeze_sha256':args.freeze_sha256,'exclusive':True},True)
    result = study(p,args.freeze_sha256,first)
    artifact(out/'study.json',result,first)
    audit = verify(p,record.load(out/'study.json'))
    artifact(out/'audit.json',audit,first)
    print(json.dumps({'status':'PASS','counts':result['counts'],'scientific_sha256':
                      {key:record.sha(out/f'{key}.json') for key in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
