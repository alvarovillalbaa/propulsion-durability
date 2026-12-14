"""Bounded single public GETs with explicit plans and exclusive evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent


class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urllib.parse.urlsplit(newurl)
        if parsed.scheme != 'https' or parsed.hostname not in {'data.mendeley.com', 'prod-dcd-datasets-public-files-eu-west-1.s3.eu-west-1.amazonaws.com'}:
            raise ValueError('unregistered redirect destination')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan', default='acquisition-plan.json')
    parser.add_argument('--request-key', default='initial_requests')
    args = parser.parse_args()
    plan_path = HERE/args.plan
    plan = json.loads(plan_path.read_bytes())
    rows = []
    for item in plan[args.request_key]:
        target = HERE/'source'/item['id']
        assert not target.exists() and not target.with_suffix('.receipt.json').exists()
        target.parent.mkdir(exist_ok=True)
        row = {'request': item, 'recorded_at': datetime.now(timezone.utc).isoformat(), 'redirects_allowed_only_to_declared_public_hosts': True}
        request = urllib.request.Request(item['url'], headers={'User-Agent': 'Research-source-intake/1.0', 'Accept-Encoding': 'identity'})
        try:
            response = urllib.request.build_opener(Redirect()).open(request, timeout=30)
            with response:
                raw = response.read(item['maximum_bytes']+1)
                row.update(status=response.status, final_url=response.url, headers=dict(response.headers))
            assert len(raw) <= item['maximum_bytes'], 'bounded source body'
            with target.open('xb') as stream:
                stream.write(raw)
            row.update(body_path=target.name, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), transport='PASS')
        except Exception as error:
            row.update(transport='FAIL', exception=type(error).__name__, reason=str(error))
        with target.with_suffix('.receipt.json').open('x') as stream:
            json.dump(row, stream, sort_keys=True, indent=2)
            stream.write('\n')
        rows.append(row)
        print(json.dumps({k: v for k, v in row.items() if k != 'headers'}, sort_keys=True), flush=True)
    assert all(row['transport'] == 'PASS' for row in rows), 'source intake refused;receipts preserved'


if __name__ == '__main__':
    main()
