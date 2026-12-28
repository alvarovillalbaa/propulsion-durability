"""Separate source parsing,finite timing witnesses and exclusion readback."""
import argparse
from collections import Counter
import history_records as record
import history_audit as domain

def main():
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['capture','replay']);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256',required=True);parser.add_argument('--audit-sha256');a=parser.parse_args()
    p=record.checked(a.freeze_sha256);target=record.HERE/'results/audit.json'
    try:
        assert record.sha(record.HERE/'results/study.json')==a.study_sha256
        if a.mode=='replay':assert record.sha(target)==a.audit_sha256
        raw,covers=record.read_covers(record.HERE/'results/lower-proofs.json.gz');report=record.load(record.HERE/'results/study.json');assert record.digest(raw)==report['lower_proof_payload_sha256'] and len(raw)==report['lower_proof_payload_bytes'] and record.encoded(covers)==raw
        counts=Counter();summary=domain.verify(report,covers,p,a.freeze_sha256,counts)
        result={'status':'PASS','version':record.VERSION,'freeze_sha256':a.freeze_sha256,'study_sha256':a.study_sha256,'counts':dict(counts),'summary':summary,
            'new_primary_constructor_or_optimizer_imported':False,'accepted_source_transcription_reused':True,'written_timing_and_linear_duality_theory_shared':True,'Decimal_transcendental_library_shared':True,
            'formal_proof_checker':False,'new_measurements':0,'operating_authority':'none'}
        record.checked(a.freeze_sha256)
        if a.mode=='capture':record.write(target,result)
        else:assert target.read_bytes()==record.encoded(result),'exact audit replay'
        print({'status':'PASS','sha256':record.sha(target),'counts':result['counts']})
    except Exception as e:
        fail=record.HERE/('results/first-failure-audit-'+a.mode+'.json')
        if not fail.exists():record.write(fail,{'status':'FAIL','type':type(e).__name__,'reason':str(e)})
        raise

if __name__=='__main__':main()
