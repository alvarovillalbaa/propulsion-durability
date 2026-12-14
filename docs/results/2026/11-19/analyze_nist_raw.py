"""Complete source-locator tables;no statistical refit or physical identity claim."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = Path(__file__).resolve().parents[4]; STAGE = OWNER/'successors/nist-raw-reconciliation-v1.0.1'; PARENT = OWNER/'successors/nist-raw-reconciliation-v1'
sys.path.insert(0, str(STAGE)); import run
record = run.record
FREEZE = '1cdf5d43d003dc8cd41cb14a6e9a6a12c79aa85e324ad3ead4df98c646bd253d'
ACQUISITION = 'd9cc2c51e6d1277e37d97e85580390d10b24ba6df5c09b6266f845976590d9c5'
STUDY = 'fa7e84b20d273abd7f4a4adddfeb0285938872c1a1217de6bc98246542283b2a'
AUDIT = 'd6e8ff67c5b5ad3b521aa0a0f3e37ba6fd81dae521b28cbe8ffd63e230dea0aa'

def csv_bytes(rows):
    stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode()

def analyze():
    run.checked(FREEZE)
    for name, pin in [('acquisition.json', ACQUISITION), ('study.json', STUDY), ('audit.json', AUDIT)]: assert record.sha(STAGE/'results'/name) == pin
    report = record.load(STAGE/'results/study.json'); audit = record.load(STAGE/'results/audit.json'); view = record.load(STAGE/'results/acquisition.json'); r = report['reconciliation']
    assert report['status'] == audit['status'] == view['status'] == 'PASS'; links = []; groups = []; sources = []
    for link in r['locator_links']:
        links.append({**{k: v for k, v in link.items() if k not in ('raw_candidate_positions', 'physical_unit_id')},
            'raw_candidate_positions': ';'.join(map(str, link['raw_candidate_positions'])), 'candidate_count': len(link['raw_candidate_positions']), 'physical_unit_id': 'UNKNOWN'})
    for g in r['value_groups']:
        groups.append({'life_thousand_cycles': g['life_thousand_cycles'], 'multiplicity': g['multiplicity'], 'raw_positions': ';'.join(map(str, g['raw_positions'])), 'old_source_entry_ids': ';'.join(g['old_source_entry_ids'])})
    for source in view['rows']:
        sources.append({'id': source['id'], 'url': source['url'], 'effective_url': source['effective_url'], 'bytes': source['body']['bytes'], 'sha256': source['body']['sha256'],
            'body_owner_path': source['body']['owner_path'], 'source_declared_content_type': source['headers'].get('content-type', 'ABSENT_IN_RESPONSE'),
            'explicit_type_view': source.get('explicit_type_view', 'UNCHANGED_HTML_RESPONSE'), 'inherited_source_status': source['inherited_source_status']})
    tables = {'nist-raw-locator-links.csv': links, 'nist-raw-value-groups.csv': groups, 'nist-raw-sources.csv': sources}; payloads = {n: csv_bytes(v) for n, v in tables.items()}
    old_card = record.load(OWNER/'successors/nist-fatigue-tail-v1/source-card.json')
    unknown = ('physical_unit_ids', 'minimum_stress', 'stress_ratio_R', 'temperature', 'frequency', 'lot_ids', 'reported_life_rounding_model')
    assert all(old_card[k] is None for k in unknown) and old_card['raw_HTTP_body_acquired'] is False and old_card['iid_continuous_sampling_verified'] is False
    result = {'version': run.VERSION, 'status': 'PASS', 'analyzer_sha256': record.sha(Path(__file__)), 'pins': {'freeze': FREEZE, 'typed_acquisition': ACQUISITION, 'study': STUDY, 'audit': AUDIT},
        'counts': audit['counts'], 'raw_bytes': view['raw_bytes'], 'logical_source_GETs': view['logical_source_GETs_cumulative'], 'HTTP_GET_attempts': view['HTTP_GET_attempts_cumulative'],
        'additional_GETs_after_type_correction': 0, 'source_body_copies': 0, 'distinct_printed_values': r['distinct_printed_values'], 'repeated_value_groups': r['repeated_value_groups'],
        'entries_with_multiple_candidates': r['entries_with_multiple_raw_candidates'], 'compatible_numeric_bijections': r['compatible_numeric_bijections'],
        'raw_matches_web_row_major': r['raw_matches_web_row_major'], 'raw_matches_web_column_major': r['raw_matches_web_column_major'],
        'filename_literals': r['raw_internal_DAT_literals'], 'source_MIME_declared_for_data': False, 'old_source_card_kept_historical': True,
        'physical_metadata_still_unknown': list(unknown), 'prior_statistical_outcomes_unchanged': True, 'statistical_refit': False,
        'new_source_observations': 0, 'new_physical_tests': 0, 'physical_unit_identity_recovered': False, 'IID_sampling_verified': False,
        'qualified_material_or_component_life': False, 'operating_authority': 'none', 'CSV': {n: {'rows': len(tables[n]), 'sha256': hashlib.sha256(b).hexdigest()} for n, b in payloads.items()}}
    return result, tables, payloads

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--check', action='store_true'); a = p.parse_args(); result, tables, payloads = analyze()
    if a.check:
        assert (OUT/'nist-raw-analysis.json').read_bytes() == record.encoded(result)
        for n, b in payloads.items(): assert (OUT/n).read_bytes() == b
    else:
        record.write(OUT/'nist-raw-analysis.json', result)
        for n, b in payloads.items():
            with (OUT/n).open('xb') as stream: stream.write(b)
    print({'status': 'PASS', 'counts': result['counts'], 'raw_bytes': result['raw_bytes'], 'matching_bijections': result['compatible_numeric_bijections']})
