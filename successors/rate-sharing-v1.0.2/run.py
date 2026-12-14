"""Capture or verify the rate-sharing report and its independent audit."""
import argparse
import json

import bundle
from bundle import record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('phase', choices=['study', 'audit'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    cli.add_argument('--audit-sha256')
    a = cli.parse_args()
    protocol, science_protocol = bundle.checked(a.freeze_sha256)
    directory = bundle.HERE/'results'
    path = directory/(a.phase+'.json')
    study_path = directory/'study.json'
    capture = a.mode == 'capture'
    if a.phase == 'audit' or not capture:
        assert record.sha(study_path) == a.study_sha256
    if capture:
        record.write(directory/('first-'+a.phase+'-attempt.json'),
                     {'freeze_sha256': a.freeze_sha256, 'study_sha256': a.study_sha256, 'exclusive': True})

    if a.phase == 'study':
        import study
        report = study.run(bundle.SCIENCE_PIN, science_protocol, False)
        if capture:
            compressed, manifest = bundle.encode_full(report, protocol)
            with (directory/bundle.ARCHIVE).open('xb') as archive:
                archive.write(compressed)
        else:
            manifest = record.load(study_path)['full_report']
        _, raw = bundle.read_full(directory, manifest, protocol)
        assert raw == record.encoded(report)
        value = bundle.summarize(report, a.freeze_sha256, manifest)
        expected = a.study_sha256
    else:
        import audit
        summary = record.load(study_path)
        manifest = summary['full_report']
        report, _ = bundle.read_full(directory, manifest, protocol)
        assert summary == bundle.summarize(report, a.freeze_sha256, manifest)
        proof = audit.run(bundle.SCIENCE_PIN, manifest['canonical_sha256'], report, science_protocol)
        assert proof['study_sha256'] == manifest['canonical_sha256']
        value = {**proof, 'freeze_sha256': a.freeze_sha256, 'study_sha256': a.study_sha256,
                 'scientific_freeze_sha256': proof['freeze_sha256'],
                 'scientific_study_sha256': proof['study_sha256'], 'gzip_sha256': manifest['gzip_sha256']}
        expected = a.audit_sha256

    if capture:
        record.write(path, value)
    else:
        assert record.sha(path) == expected and path.read_bytes() == record.encoded(value)
    print(json.dumps({'status': 'PASS', 'counts': value['counts'], 'sha256': record.sha(path)}, sort_keys=True))


if __name__ == '__main__':
    main()
