"""Freeze-bound capture and replay of affine rate transfer."""

import argparse
from fractions import Fraction as Q
import json

from affine_audit import verify
from affine_fit import counts, model_rows, solve
from affine_source import HERE, OWNER, Q_LOW, ROLE_KEYS, inherited, inputs, need, shape_rows, trim


def study(p,pin,capture):
    accepted,single,manifest,ledger,blocks,spec,prior_layout = inputs(p)
    record = inherited.parent()
    model,simplex = (record.margin.ancestor(k) for k in ('model','simplex'))
    kernel = record.module('_load_affine_linear',record.PRIOR_KERNEL/'linear.py')
    with record.margin.open_record.old_modules() as shared:
        hulls = shared.parent()['block_hulls']
    layout,rows = model.row_list(spec,blocks,hulls)
    need(record.pack(layout)==prior_layout,'same ordered loads and literal rows')
    first = layout['groups'][0]['variable']
    by_block = {b['block_id']:b['record'] for b in blocks}
    trimmed = {}
    cases = []
    for prior in accepted['cases']:
        margin,shape,train,test = (prior[k] for k in ('margin','shape','train','test'))
        if margin not in trimmed:
            trimmed[margin] = list(trim(rows,Q(margin)))
        train_error = Q(single[margin,shape,train]['minimum_mm'])
        own = Q(single[margin,shape,test]['minimum_mm'])
        previous = Q(prior['any_training_optimal_rates']['optimum_mm'])
        need(train_error==Q(prior['training_optimum_mm']) and own==Q(prior['test_own_optimum_mm']),
             'same per-specimen optima')
        shaped = trimmed[margin]+list(shape_rows(layout,shape))
        problem = model_rows(layout,shaped,by_block,train,test,train_error)
        fit = solve(model,simplex,kernel,problem,prior['case_id'],p,capture)
        point = fit['primal']
        fit['offset_mm_per_kcycle'] = point[Q_LOW]-point[first]
        need(own<=fit['optimum_mm']<=previous,'nested independent, affine and multiplicative optima')
        cases.append({**{k:prior[k] for k in ROLE_KEYS},'training_optimum_mm':train_error,'test_own_optimum_mm':own,
                      'multiplicative_optimum_mm':previous,'fit':fit})
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'counts':counts(cases),'cases':cases,
            'source_manifest':manifest,'slot_ledger':ledger,'new_measurements':0,'physical_validation':False}


def save(path,value,capture):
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
    path = HERE/'freeze.json'
    pin = args.freeze_sha256
    need(record.sha(path)==pin,'externally pinned run')
    frozen,p = [record.load(HERE/f'{name}.json') for name in ('freeze','protocol')]
    need(frozen['version']==p['version'] and frozen['before_first_calculation'],'same registered design')
    for base, mapping in ((HERE,frozen['files_sha256']),(OWNER,p['source_files_sha256'])):
        for name,digest in mapping.items():
            need(record.sha(record.child(base,name))==digest,f'pinned source {name}')
    capture = args.mode=='capture'
    out = HERE/'results'
    if capture:
        out.mkdir()
        save(out/'first-attempt.json',{'freeze_sha256':pin,'exclusive':True},True)
    result = study(p,pin,capture)
    save(out/'study.json',result,capture)
    save(out/'audit.json',verify(p,record.load(out/'study.json')),capture)
    print(json.dumps({'status':'PASS','counts':result['counts'],'scientific_sha256':
                      {name:record.sha(out/f'{name}.json') for name in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
