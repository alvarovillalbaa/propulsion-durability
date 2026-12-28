"""The missing-MIME correction accepts no conflicting type or bad body."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import run

class Type(unittest.TestCase):
    def fixture(self):
        raw = ('BIRBSAUN.DAT\n\n'+'\n'.join(map(str, range(1000, 1101)))+'\n').encode()
        row = {'curl_returncode': 0, 'HTTP_status_chain': [200], 'effective_url': 'https://example.invalid/data', 'headers': {}, 'body': {'bytes': len(raw)}}
        return raw, row, {'allowed_effective_urls': [row['effective_url']]}
    def test_explicit_missing_header(self): self.assertIn('not_a_declared_HTTP_MIME', run.type_data(*self.fixture()))
    def test_conflicting_declared_type_refused(self):
        raw, row, spec = self.fixture(); row['headers']['content-type'] = 'application/binary'
        with self.assertRaises(ValueError): run.type_data(raw, row, spec)
    def test_bad_status_refused(self):
        raw, row, spec = self.fixture(); row['HTTP_status_chain'] = [404]
        with self.assertRaises(ValueError): run.type_data(raw, row, spec)
    def test_failed_terminal_refused(self):
        raw, row, spec = self.fixture(); row['curl_returncode'] = 28
        with self.assertRaises(ValueError): run.type_data(raw, row, spec)
    def test_foreign_URL_refused(self):
        raw, row, spec = self.fixture(); row['effective_url'] = 'https://other.invalid/data'
        with self.assertRaises(ValueError): run.type_data(raw, row, spec)
    def test_short_body_refused(self):
        raw, row, spec = self.fixture()
        with self.assertRaises(ValueError): run.type_data(raw[:-1], row, spec)
    def test_wrong_count_refused(self):
        raw, row, spec = self.fixture(); raw += b'2000\n'; row['body']['bytes'] = len(raw)
        with self.assertRaises(ValueError): run.type_data(raw, row, spec)
    def test_non_ASCII_refused(self):
        raw, row, spec = self.fixture(); raw += b'\xff'; row['body']['bytes'] = len(raw)
        with self.assertRaises((ValueError, UnicodeError)): run.type_data(raw, row, spec)

if __name__ == '__main__': unittest.main()
