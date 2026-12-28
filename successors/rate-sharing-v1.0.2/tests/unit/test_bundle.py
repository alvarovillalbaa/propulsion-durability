import gzip
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import bundle


class BundleTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        self.path = self.directory/bundle.ARCHIVE
        self.protocol = bundle.record.load(bundle.HERE/'protocol.json')
        self.document = {'counts': {'segments': 1}, 'allowance': '1/3'}
        self.compressed, self.manifest = bundle.encode_full(self.document, self.protocol)
        self.path.write_bytes(self.compressed)

    def test_stable_encoding_and_exact_readback(self):
        self.assertEqual(bundle.encode_full(self.document, self.protocol), (self.compressed, self.manifest))
        actual, raw = bundle.read_full(self.directory, self.manifest, self.protocol)
        self.assertEqual(actual, self.document)
        self.assertEqual(raw, bundle.record.encoded(self.document))

    def test_bounds_apply_to_writer_and_reader(self):
        for key in ('gzip_bytes_limit', 'canonical_bytes_limit'):
            bounded = {**self.protocol, key: 10}
            with self.subTest(key=key):
                with self.assertRaises(AssertionError):
                    bundle.encode_full(self.document, bounded)
                with self.assertRaises(AssertionError):
                    bundle.read_full(self.directory, self.manifest, bounded)

    def test_rejects_wrong_hashes_and_lengths(self):
        for key, wrong in [('gzip_sha256', '0'*64), ('canonical_sha256', '0'*64),
                           ('gzip_bytes', 1), ('canonical_bytes', 1)]:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                bundle.read_full(self.directory, {**self.manifest, key: wrong}, self.protocol)

    def test_rejects_duplicate_keys_even_with_matching_hashes(self):
        raw = b'{"a":1,"a":2}\n'
        compressed = gzip.compress(raw, mtime=0)
        self.path.write_bytes(compressed)
        matching = {'path': bundle.ARCHIVE, 'canonical_bytes': len(raw), 'gzip_bytes': len(compressed),
                    'canonical_sha256': sha256(raw).hexdigest(), 'gzip_sha256': sha256(compressed).hexdigest()}
        with self.assertRaises(AssertionError):
            bundle.read_full(self.directory, matching, self.protocol)
