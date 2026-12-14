"""Offline plan and terminal receipts for two normal public HTTPSrequests."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import shlex
import tempfile
import record

def command(spec, folder):
    prefix = Path(folder)/spec['id']
    return ['curl', '-LsS', '--max-redirs', '2', '--retry', '0', '--connect-timeout', '10', '--max-time', '45', '--max-filesize', '65536',
        '--proto', '=https', '--proto-redir', '=https', '--dump-header', str(prefix)+'.headers', '--output', str(prefix)+'.body', '--stderr', str(prefix)+'.stderr', '--write-out', '%{url_effective}', spec['url']]

def headers(raw):
    history = []; selected = {}
    for line in raw.decode('iso-8859-1').splitlines():
        if line.startswith('HTTP/'): history.append(int(line.split()[1])); selected = {}
        elif ':' in line:
            k, v = line.split(':', 1)
            if k.lower() in ('content-type', 'content-length', 'last-modified', 'etag', 'date'): selected[k.lower()] = v.strip()
    return history, selected

def prepare(pin):
    record.checked(pin)
    if (record.HERE/'results').exists() or (record.HERE/'raw').exists(): raise ValueError('preserve first raw acquisition')
    folder = Path(tempfile.mkdtemp(prefix='ae05-nist-raw-', dir='/private/tmp')); specs = record.load(record.HERE/'requests.json')['sources']
    plan = {'freeze_sha256': pin, 'temporary_folder': str(folder), 'rows': [{'id': s['id'], 'command': command(s, folder)} for s in specs]}
    record.write(record.HERE/'results/transfer-plan.json', plan)
    for r in plan['rows']: print({'id': r['id'], 'command': shlex.join(r['command']).replace('=https', "'=https'")})

def capture(pin, key, returncode, effective_url):
    record.checked(pin); plan = record.load(record.HERE/'results/transfer-plan.json'); specs = record.load(record.HERE/'requests.json')['sources']
    index = next(i for i, s in enumerate(specs) if s['id'] == key); prefix = Path(plan['temporary_folder'])/key
    if any(not (record.HERE/('results/transfer-'+s['id']+'.json')).exists() for s in specs[:index]): raise ValueError('serial source order')
    if plan['rows'][index]['command'] != command(specs[index], prefix.parent): raise ValueError('source command drift')
    hp, bp, ep = (Path(str(prefix)+suffix) for suffix in ('.headers', '.body', '.stderr'))
    history, selected = headers(hp.read_bytes() if hp.exists() else b''); raw = bp.read_bytes() if bp.exists() else b''; redirects = sum(300 <= code < 400 for code in history)
    types = ('text/plain', 'application/octet-stream') if key == 'data' else ('text/html', 'text/plain')
    complete = returncode == 0 and bool(history) and history[-1] == 200 and redirects <= 2 and effective_url in specs[index]['allowed_effective_urls'] and 0 < len(raw) <= 65536 and selected.get('content-type', '').split(';')[0].strip() in types
    path = record.HERE/'raw'/(key+('.body' if complete else '.failed-body')); path.parent.mkdir(exist_ok=True)
    with path.open('xb') as stream: stream.write(raw[:65536])
    result = {'id': key, 'url': specs[index]['url'], 'effective_url': effective_url, 'curl_returncode': returncode, 'HTTP_status_chain': history,
        'http_GET_attempts_including_redirects': 1+redirects, 'status': 'ACQUIRED' if complete else 'RETAINED_SOURCE_FAILURE', 'headers': selected,
        'body': {'path': str(path.relative_to(record.HERE)), 'sha256': record.sha(path), 'bytes': path.stat().st_size}, 'recorded_at': datetime.now(timezone.utc).isoformat()}
    if not complete: result['stderr'] = ep.read_text()[:4096] if ep.exists() else ''
    record.write(record.HERE/('results/transfer-'+key+'.json'), result)
    for p in (hp, bp, ep):
        if p.exists(): p.unlink()
    print({'id': key, 'status': result['status'], 'bytes': path.stat().st_size})

def finish(pin):
    record.checked(pin); plan = record.load(record.HERE/'results/transfer-plan.json'); rows = [record.load(record.HERE/('results/transfer-'+r['id']+'.json')) for r in plan['rows']]
    Path(plan['temporary_folder']).rmdir()
    record.write(record.HERE/'results/acquisition.json', {'status': 'PASS' if all(r['status'] == 'ACQUIRED' for r in rows) else 'INCOMPLETE', 'freeze_sha256': pin, 'rows': rows,
        'logical_source_GETs': 2, 'HTTP_GET_attempts_including_redirects': sum(r['http_GET_attempts_including_redirects'] for r in rows), 'automatic_retries': 0,
        'raw_bytes': sum(r['body']['bytes'] for r in rows), 'temporary_directory_removed': True})
    print({'status': record.load(record.HERE/'results/acquisition.json')['status'], 'acquisition_sha256': record.sha(record.HERE/'results/acquisition.json')})

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('prepare', 'record', 'finish')); p.add_argument('--freeze-sha256', required=True); p.add_argument('--id'); p.add_argument('--returncode', type=int); p.add_argument('--effective-url'); a = p.parse_args()
    if a.mode == 'prepare': prepare(a.freeze_sha256)
    elif a.mode == 'record': capture(a.freeze_sha256, a.id, a.returncode, a.effective_url)
    else: finish(a.freeze_sha256)
