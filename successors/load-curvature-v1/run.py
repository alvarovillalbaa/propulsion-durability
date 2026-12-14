"""Capture the first study or reproduce it from the accepted basis records."""
import argparse
import json
import sys

import record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('phase',choices=('study','audit'))
    cli.add_argument('--freeze-sha256',required=True)
    cli.add_argument('--study-sha256')
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    directory = record.HERE/'results'
    path = directory/(args.phase+'.json')
    source = directory/'study.json'
    capture = args.mode == 'capture'
    if args.phase == 'audit' or not capture:
        record.need(record.sha(source) == args.study_sha256,'explicit study identity')
    if args.phase == 'audit' and not capture:
        record.need(record.sha(path) == args.audit_sha256,'explicit audit identity')
    if capture:
        record.write(directory/('first-'+args.phase+'-attempt.json'),
                     {'freeze_sha256':args.freeze_sha256,'study_sha256':args.study_sha256,'exclusive':True})
    if args.phase == 'study':
        import study
        result = study.run(args.freeze_sha256,p,capture)
    else:
        record.need(not {'study','linear','benchmark'} & sys.modules.keys(),'no new primary or optimizer import')
        import audit
        result = audit.verify(record.load(source),args.freeze_sha256,args.study_sha256,p)
    if capture:
        record.write(path,result)
    else:
        record.need(path.read_bytes() == record.encoded(result),'exact replay')
    print(json.dumps({'status':'PASS','counts':result['counts'],'sha256':record.sha(path)},sort_keys=True))


if __name__ == '__main__':
    main()
