"""All-source audit of rate supports,normal equations,scores and prefix isolation."""
import argparse
import block_records as record
import block_audit as domain


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256', required=True)
    parser.add_argument('--audit-sha256')
    args = parser.parse_args()
    protocol = record.checked(args.freeze_sha256)
    target = record.HERE/'results/audit.json'
    try:
        assert record.sha(record.HERE/'results/study.json') == args.study_sha256
        if args.mode == 'replay':
            assert record.sha(target) == args.audit_sha256
        raw, tapes = record.uncompressed(record.HERE/'results/tape.json.gz')
        assert record.encoded(tapes) == raw
        report = record.load(record.HERE/'results/study.json')
        counts = domain.verify(report, tapes, protocol, args.freeze_sha256)
        result = {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': args.freeze_sha256,
            'study_sha256': args.study_sha256, 'counts': counts, 'summary': report['counts'],
            'primary_model_or_source_imported': False, 'shared_written_OLS_Fraction_IO_and_score_accumulator': True,
            'formal_proof_checker': False, 'independent_physical_measurement': False, 'native_predictor_admitted': False,
            'operating_authority': 'none'}
        record.checked(args.freeze_sha256)
        if args.mode == 'capture':
            record.write(target, result)
        else:
            assert target.read_bytes() == record.encoded(result), 'exact independent replay'
        print({'status': 'PASS', 'sha256': record.sha(target), 'counts': counts})
    except Exception as error:
        failure = record.HERE/('results/first-failure-audit-'+args.mode+'.json')
        if not failure.exists():
            record.write(failure, {'status': 'FAIL', 'type': type(error).__name__, 'reason': str(error)})
        raise


if __name__ == '__main__':
    main()
