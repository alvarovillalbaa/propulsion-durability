"""Separate raw grammar,HTML extraction and relational occurrence audit."""
import argparse
import html
import re
import sys
import record

def need(value, reason):
    if not value: raise ValueError(reason)

def raw_data(raw):
    need(len(raw) <= 65536, 'independent raw cap'); text = raw.decode('ascii').replace('\r\n', '\n').replace('\r', '\n').rstrip('\n \t')
    candidates = [m for m in re.finditer(r'(?m)^(?:[ \t]*[0-9]+(?:[ \t]+[0-9]+)*[ \t]*(?:\n|$))+', text) if m.end() == len(text)]
    need(len(candidates) == 1, 'independent isolated trailing numeric block'); block = candidates[0]
    tokens = block.group().split(); need(len(tokens) == 101, 'independent101raw positions')
    values = list(map(int, tokens)); need(min(values) > 0, 'independent positive lives')
    header = '\n'.join(text[:block.start()].splitlines()); names = sorted(set(re.findall(r'\b[A-Z][A-Z0-9_]*\.DAT\b', header)))
    return values, header, names

def grid(text):
    lines = [s.split() for s in text.splitlines() if s.strip()]
    need([len(s) for s in lines] == [6]*16+[5], 'independent17x6exceptlast grid')
    need(all(re.fullmatch('[0-9]+', v) and int(v) > 0 for row in lines for v in row), 'independent numeric grid')
    return [list(map(int, row)) for row in lines]

def background(raw):
    need(len(raw) <= 65536, 'independent background cap'); text = raw.decode('utf-8')
    plain = ' '.join(html.unescape(re.sub(r'<[^>]*>', ' ', text)).split())
    need(all(s in plain for s in ('6061-T6', 'thousands of cycles', '21,000 psi')), 'independent material/unit/stress context')
    choices = []
    for block in re.findall(r'<pre\b[^>]*>(.*?)</pre\s*>', text, re.IGNORECASE|re.DOTALL):
        try: choices.append(grid(html.unescape(re.sub(r'<[^>]*>', '', block))))
        except ValueError: pass
    need(len(choices) == 1, 'independent one complete numeric pre'); return choices[0]

def reconcile(raw, page, old_text, old_records):
    values, header, names = raw_data(raw); rows = background(page); old_rows = grid(old_text.decode('ascii'))
    need(rows == old_rows and len(old_records) == 101, 'independent complete old/background grid')
    flat = [v for row in rows for v in row]; need(sorted(values) == sorted(flat), 'independent complete sorted occurrence list')
    coordinates = []
    for row_index in range(17):
        for column in range(len(rows[row_index])): coordinates.append((row_index+1, column+1, rows[row_index][column]))
    links = []
    for record, (row, col, value) in zip(old_records, coordinates, strict=True):
        need(record['source_entry_id'] == f'nist-grid-r{row:02d}-c{col:02d}' and record['printed_life_thousand_cycles'] == value and record['life_cycles'] == value*1000 and record['physical_unit_id'] is None, 'independent old locator/value/units/identity')
        matches = [i+1 for i, observed in enumerate(values) if observed == value]
        links.append({'old_source_entry_id': record['source_entry_id'], 'life_thousand_cycles': value, 'life_cycles': value*1000,
            'background_row': row, 'background_column': col, 'raw_candidate_positions': matches, 'physical_unit_id': None})
    groups = []; ways = 1
    for value in sorted(set(values)):
        positions = [i+1 for i, v in enumerate(values) if v == value]; ids = [r['old_source_entry_id'] for r in links if r['life_thousand_cycles'] == value]
        need(len(positions) == len(ids), 'independent group multiplicity')
        for k in range(2, len(positions)+1): ways *= k
        groups.append({'life_thousand_cycles': value, 'multiplicity': len(positions), 'raw_positions': positions, 'old_source_entry_ids': ids})
    column_major = []
    for col in range(6):
        for row in rows:
            if col < len(row): column_major.append(row[col])
    return {'source_entries': 101, 'raw_header_text': header, 'raw_internal_DAT_literals': names, 'URL_basename': 'BIRNSAUN.DAT',
        'literal_filename_mismatch': any(n != 'BIRNSAUN.DAT' for n in names) if names else None, 'raw_values_thousand_cycles': values,
        'background_grid_thousand_cycles': rows, 'old_transcription_ordered_equal': True, 'raw_background_multiset_equal': True,
        'old_study_values_and_cycle_conversion_equal': True, 'raw_matches_web_row_major': values == flat, 'raw_matches_web_column_major': values == column_major,
        'raw_values_nondecreasing': all(values[k] <= values[k+1] for k in range(100)), 'distinct_printed_values': len(groups),
        'repeated_value_groups': sum(g['multiplicity'] > 1 for g in groups), 'entries_with_multiple_raw_candidates': sum(len(r['raw_candidate_positions']) > 1 for r in links),
        'candidate_locator_edges': sum(len(r['raw_candidate_positions']) for r in links), 'compatible_numeric_bijections': ways, 'value_groups': groups, 'locator_links': links,
        'physical_identity_or_chronology_inferred': False}

def verify(report, pin, acquisition_sha, study_sha):
    record.checked(pin); need(record.sha(record.HERE/'results/acquisition.json') == acquisition_sha, 'independent acquisition pin')
    old = record.OWNER/'successors/nist-fatigue-tail-v1'; prior = record.load(old/'results/study.json')
    expected = {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'acquisition_sha256': acquisition_sha,
        'prior_study_sha256': record.sha(old/'results/study.json'), 'prior_audit_sha256': record.sha(old/'results/independent.json'),
        'prior_source_card_sha256': record.sha(old/'source-card.json'), 'prior_models_or_outcomes_changed': False, 'raw_HTTP_bodies_retained': True,
        'new_source_observations': 0, 'new_physical_tests': 0, 'new_untouched_holdout': False, 'physical_unit_identity_recovered': False,
        'censoring_or_rounding_mechanism_verified': False, 'IID_sampling_verified': False, 'qualified_material_or_component_life': False, 'operating_authority': 'none'}
    need(set(report) == set(expected)|{'reconciliation'}, 'complete reconciliation report fields')
    for k, v in expected.items(): need(type(report[k]) is type(v) and report[k] == v, 'reconciliation metadata:'+k)
    acquired = record.load(record.HERE/'results/acquisition.json'); specs = record.load(record.HERE/'requests.json')['sources']; bodies = {}
    need(acquired['status'] == 'PASS' and len(acquired['rows']) == len(specs) == 2 and acquired['logical_source_GETs'] == 2 and acquired['automatic_retries'] == 0, 'complete source schedule')
    for source, spec in zip(acquired['rows'], specs, strict=True):
        path = record.HERE/source['body']['path']
        need(source['id'] == spec['id'] and source['url'] == spec['url'] and source['effective_url'] in spec['allowed_effective_urls'] and path.parent == record.HERE/'raw' and not path.is_symlink() and record.sha(path) == source['body']['sha256'], 'official raw/effective source binding')
        bodies[spec['id']] = path.read_bytes()
    value = reconcile(bodies['data'], bodies['background'], (old/'sources/nist-background-table.txt').read_bytes(), prior['source_records'])
    need(report['reconciliation'] == value, 'every header,value,occurrence,unit and locator relation')
    need(not {'reconcile', 'study'}.intersection(sys.modules), 'primary reconciliation/study import')
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'acquisition_sha256': acquisition_sha, 'study_sha256': study_sha,
        'counts': {'raw_values': 101, 'background_values': 101, 'old_transcription_values': 101, 'old_study_unit_conversions': 101,
            'locator_links': 101, 'value_groups': len(value['value_groups']), 'candidate_locator_edges': value['candidate_locator_edges']},
        'primary_parser_or_study_imported': False, 'separate_grammar_HTML_and_relational_join': True, 'new_statistical_fit': False,
        'new_physical_evidence': False, 'network_calls': 0, 'operating_authority': 'none'}

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('capture', 'replay')); p.add_argument('--freeze-sha256', required=True); p.add_argument('--acquisition-sha256', required=True); p.add_argument('--study-sha256', required=True); p.add_argument('--audit-sha256'); a = p.parse_args()
    original, target = record.HERE/'results/study.json', record.HERE/'results/audit.json'; need(record.sha(original) == a.study_sha256, 'external study pin')
    need(a.mode != 'capture' or not target.exists(), 'preserve first source audit')
    if a.mode == 'replay': need(record.sha(target) == a.audit_sha256, 'external audit pin')
    result = verify(record.load(original), a.freeze_sha256, a.acquisition_sha256, a.study_sha256)
    if a.mode == 'capture': record.write(target, result)
    else: need(record.encoded(result) == target.read_bytes(), 'byte-exact independent replay')
    print({'status': 'PASS', 'mode': a.mode, 'sha256': record.sha(target), 'counts': result['counts']})
