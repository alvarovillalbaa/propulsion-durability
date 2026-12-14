"""Raw-body/table consistency,with occurrence ambiguity retained."""
from collections import Counter, defaultdict
from html.parser import HTMLParser
from math import factorial
import re

def numeric_line(text): return bool(text.strip()) and all(re.fullmatch(r'[0-9]+', t) for t in text.split())
def raw_data(raw):
    if len(raw) > 65536: raise ValueError('source byte cap')
    lines = raw.decode('ascii').splitlines(); end = len(lines)
    while end and not lines[end-1].strip(): end -= 1
    start = end
    while start and numeric_line(lines[start-1]): start -= 1
    values = [int(t) for line in lines[start:end] for t in line.split()]
    if len(values) != 101 or min(values) <= 0: raise ValueError('complete101positive raw lifetime entries required')
    header = '\n'.join(lines[:start]); names = sorted(set(re.findall(r'\b[A-Z][A-Z0-9_]*\.DAT\b', header)))
    return values, header, names

class Page(HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.depth = 0; self.current = []; self.blocks = []; self.text = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() == 'pre': self.depth += 1
    def handle_endtag(self, tag):
        if tag.lower() == 'pre':
            self.depth -= 1
            if self.depth == 0: self.blocks.append(''.join(self.current)); self.current = []
    def handle_data(self, text):
        self.text.append(text)
        if self.depth: self.current.append(text)

def table(text):
    rows = [line.split() for line in text.splitlines() if line.strip()]
    if [len(r) for r in rows] != [6]*16+[5] or any(not re.fullmatch(r'[0-9]+', v) or int(v) <= 0 for r in rows for v in r): raise ValueError('exact17row101value table required')
    return [list(map(int, r)) for r in rows]

def background(raw):
    if len(raw) > 65536: raise ValueError('background byte cap')
    page = Page(); page.feed(raw.decode('utf-8')); context = ' '.join(' '.join(page.text).split())
    if not all(s in context for s in ('6061-T6', 'thousands of cycles', '21,000 psi')): raise ValueError('official material/unit/stress context')
    choices = []
    for text in page.blocks:
        try: choices.append(table(text))
        except ValueError: pass
    if len(choices) != 1: raise ValueError('one exact source numeric PREtable required')
    return choices[0]

def reconcile(raw, html, old_text, old_records):
    values, header, names = raw_data(raw); grid = background(html); old_grid = table(old_text.decode('ascii'))
    row_major = [x for row in grid for x in row]; previous = [x for row in old_grid for x in row]
    if grid != old_grid or len(old_records) != 101: raise ValueError('background/old transcription grid mismatch')
    coordinates = [(row, col, value) for row, line in enumerate(grid, 1) for col, value in enumerate(line, 1)]
    for record, (row, col, value) in zip(old_records, coordinates, strict=True):
        if record['source_entry_id'] != f'nist-grid-r{row:02d}-c{col:02d}' or record['printed_life_thousand_cycles'] != value or record['life_cycles'] != 1000*value or record['physical_unit_id'] is not None: raise ValueError('old locator,value,unit conversion or physical identity drift')
    raw_counts, web_counts = Counter(values), Counter(row_major)
    if raw_counts != web_counts or web_counts != Counter(previous): raise ValueError('complete occurrence multiset mismatch')
    positions = defaultdict(list)
    for i, value in enumerate(values, 1): positions[value].append(i)
    links = [{'old_source_entry_id': record['source_entry_id'], 'life_thousand_cycles': value, 'life_cycles': 1000*value,
        'background_row': row, 'background_column': col, 'raw_candidate_positions': positions[value], 'physical_unit_id': None}
        for record, (row, col, value) in zip(old_records, coordinates, strict=True)]
    groups = [{'life_thousand_cycles': value, 'multiplicity': count, 'raw_positions': positions[value],
        'old_source_entry_ids': [link['old_source_entry_id'] for link in links if link['life_thousand_cycles'] == value]} for value, count in sorted(raw_counts.items())]
    ways = 1
    for count in raw_counts.values(): ways *= factorial(count)
    column_major = [row[c] for c in range(6) for row in grid if c < len(row)]
    return {'source_entries': 101, 'raw_header_text': header, 'raw_internal_DAT_literals': names,
        'URL_basename': 'BIRNSAUN.DAT', 'literal_filename_mismatch': any(n != 'BIRNSAUN.DAT' for n in names) if names else None,
        'raw_values_thousand_cycles': values, 'background_grid_thousand_cycles': grid, 'old_transcription_ordered_equal': True,
        'raw_background_multiset_equal': True, 'old_study_values_and_cycle_conversion_equal': True,
        'raw_matches_web_row_major': values == row_major, 'raw_matches_web_column_major': values == column_major,
        'raw_values_nondecreasing': all(a <= b for a, b in zip(values, values[1:])), 'distinct_printed_values': len(groups),
        'repeated_value_groups': sum(g['multiplicity'] > 1 for g in groups), 'entries_with_multiple_raw_candidates': sum(len(link['raw_candidate_positions']) > 1 for link in links),
        'candidate_locator_edges': sum(len(link['raw_candidate_positions']) for link in links), 'compatible_numeric_bijections': ways,
        'value_groups': groups, 'locator_links': links, 'physical_identity_or_chronology_inferred': False}
