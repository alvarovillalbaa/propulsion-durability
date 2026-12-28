"""One bounded source admission receipt;never runs a scientific fit."""
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    target = HERE/'source/acquisition.json'
    assert not target.exists()
    snapshot = json.loads((HERE/'source/snapshot-v1').read_bytes())
    listing = json.loads((HERE/'source/files-v1').read_bytes())
    assert snapshot['id'] == 'gj69dy4pcp' and snapshot['version'] == 1 and snapshot['doi'] == '10.17632/gj69dy4pcp.1'
    assert snapshot['licence']['short_name'] == 'CC BY 4.0' and not snapshot['is_confidential'] and not snapshot['is_metadata_only']
    plan = json.loads((HERE/'data-request-plan.json').read_bytes())
    assert len(listing) == len(plan['files']) == 3
    requests = []
    for name, url in [('metadata-curl', 'https://data.mendeley.com/public-api/datasets/gj69dy4pcp/versions/1'),
                      ('landing-curl', 'https://data.mendeley.com/datasets/gj69dy4pcp/1'),
                      ('snapshot-v1', 'https://data.mendeley.com/public-api/datasets/gj69dy4pcp/snapshot/1'),
                      ('files-v1', 'https://data.mendeley.com/public-api/datasets/gj69dy4pcp/files?folder_id=root&version=1')]+[(f['local'], f['url']) for f in plan['files']]:
        path, header = HERE/'source'/name, HERE/'source'/(name+'.headers')
        text = header.read_bytes().decode('iso-8859-1')
        statuses = re.findall(r'^HTTP/[^ ]+ (\d{3})', text, re.M)
        assert statuses
        locations = re.findall(r'^location: (.+?)\r?$', text, re.M | re.I)
        requests.append({'url': url, 'status': int(statuses[-1]), 'final_url': locations[-1] if locations else url,
            'body_path': name, 'bytes': path.stat().st_size, 'sha256': sha(path), 'headers_sha256': sha(header),
            'admitted': name != 'metadata-curl'})
    assert requests[0]['status'] == 404 and requests[0]['bytes'] == 180
    assert all(r['status'] == 200 for r in requests[1:])
    for item in plan['files']:
        source = next(row for row in listing if row['id'] == item['file_id'])
        assert source['filename'] == item['local'] and source['status'] == 'COMPLETED'
        assert source['content_details']['size'] == source['size'] == item['bytes']
        assert source['content_details']['sha256_hash'] == item['sha256'] == sha(HERE/'source'/item['local'])
        assert (HERE/'source'/item['local']).stat().st_size == item['bytes']
    rows = []
    for item in plan['files'][1:]:
        data = (HERE/'source'/item['local']).read_bytes()
        lines = data.decode('ascii').splitlines()
        assert lines[0].startswith('Cycles, N [cyc];') and len(lines) > 2
        numbers = [line.split() for line in lines[1:] if line.strip()]
        assert all(len(row) == 6 for row in numbers)
        converted = [[Decimal(token) for token in row] for row in numbers]
        assert all(value.is_finite() for row in converted for value in row)
        assert all(row[0] == int(row[0]) and row[2] == int(row[2]) for row in converted)
        assert all(b[0] > a[0] for a, b in zip(converted, converted[1:]))
        blocks = []
        for i, row in enumerate(converted):
            if i == 0 or row[2] != converted[i-1][2]:
                blocks.append(int(row[2]))
        assert len(blocks) == len(set(blocks)), 'contiguous source blocks'
        rows.append({'file': item['local'], 'rows': len(numbers), 'numeric_cells': 6*len(numbers),
            'source_block_ids': blocks, 'first_N': int(converted[0][0]), 'last_N': int(converted[-1][0]),
            'reported_normalized_G_values': sorted(set(str(row[1]) for row in converted)),
            'negative_coordinate_values': sum(row[3] < 0 for row in converted),
            'negative_published_rates': sum(row[4] < 0 for row in converted),
            'nonmonotone_coordinate_steps': sum(b[3] < a[3] for a, b in zip(converted, converted[1:]))})
    result = {'status': 'PASS', 'recorded_at': datetime.now(timezone.utc).isoformat(), 'dataset': snapshot['doi'],
        'license': snapshot['licence'], 'metadata_sha256': sha(HERE/'source/snapshot-v1'), 'file_listing_sha256': sha(HERE/'source/files-v1'),
        'requests': requests, 'HTTP200_bodies': 6, 'HTTP404_bodies_preserved': 1,
        'DNS_failures_preserved': ['landing.receipt.json', 'metadata.receipt.json'], 'numeric_histories': rows,
        'publisher_hashes_matched': 3, 'source_bytes_received': sum(r['bytes'] for r in requests),
        'raw_images_acquired_or_reviewed': False, 'all_version_files_or_folders_enumerated': False,
        'full_paper_review': False, 'scientific_comparison_not_started': True,
        'exposure': 'All registered numeric files inspected before numerical freeze;not a protected holdout. No physical serial,metrology,load-ratio,absolute crack geometry or failure event authenticated.'}
    assert result['source_bytes_received'] <= 3145728
    with target.open('x') as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write('\n')
    print(json.dumps({'status': 'PASS', 'source_bytes_received': result['source_bytes_received'], 'histories': rows}, sort_keys=True))


if __name__ == '__main__':
    main()
