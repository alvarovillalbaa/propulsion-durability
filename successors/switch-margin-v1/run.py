"""Capture once or replay the exact switch-margin proof."""
import argparse
import json

import record


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['capture','replay'])
    parser.add_argument('phase',choices=['study','audit'])
    parser.add_argument('--freeze-sha256',required=True)
    parser.add_argument('--study-sha256')
    parser.add_argument('--audit-sha256')
    a=parser.parse_args()
    p=record.checked(a.freeze_sha256)
    directory=record.HERE/'results'
    path=directory/(a.phase+'.json')
    if a.phase=='audit':
        study=directory/'study.json'
        record.need(record.sha(study)==a.study_sha256,'external study identity')
    if a.mode=='capture':
        record.write(directory/('first-'+a.phase+'-attempt.json'),{'freeze_sha256':a.freeze_sha256,
            'study_sha256':a.study_sha256,'preserve_on_failure':True})
    if a.phase=='study':
        from study import run
        result=run(a.freeze_sha256,p,a.mode)
        expected=a.study_sha256
    else:
        from audit import check
        result=check(record.load(study),a.freeze_sha256,a.study_sha256,p)
        expected=a.audit_sha256
    if a.mode=='capture':
        record.write(path,result)
    else:
        record.need(record.sha(path)==expected and path.read_bytes()==record.encoded(result),'exact phase replay')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'counts':result['counts']},sort_keys=True))


if __name__=='__main__':
    main()
