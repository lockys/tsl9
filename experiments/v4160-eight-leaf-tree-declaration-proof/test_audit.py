import json
from pathlib import Path
import shutil
import tempfile
import unittest
import audit

class DeltaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.base = root / 'base'; cls.eight = root / 'eight'
        shutil.copytree(audit.BASE, cls.base, symlinks=True)
        shutil.copytree(audit.EIGHT, cls.eight, symlinks=True)
        cls.expected = audit.pins()
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def mutate(self, side, path, change, reason):
        p = side / path
        old = p.read_bytes() if p.exists() else None
        try:
            change(p, old)
            with self.assertRaisesRegex(ValueError, reason): audit.compare(self.base, self.eight, self.expected)
        finally:
            if old is None: p.unlink(missing_ok=True)
            else: p.write_bytes(old)
    def test_positive(self): self.assertEqual(audit.compare(self.base, self.eight, self.expected), 440)
    def test_baseline_added(self): self.mutate(self.base, 'extra', lambda p, b: p.write_bytes(b'x'), 'baseline inventory paths')
    def test_baseline_missing(self): self.mutate(self.base, audit.SOURCE, lambda p, b: p.unlink(), 'baseline inventory paths')
    def test_baseline_changed(self): self.mutate(self.base, audit.SOURCE, lambda p, b: p.write_bytes(b + b'x'), 'baseline inventory bytes')
    def test_eight_added(self): self.mutate(self.eight, 'extra', lambda p, b: p.write_bytes(b'x'), 'eight inventory paths')
    def test_eight_missing(self): self.mutate(self.eight, audit.LEAF, lambda p, b: p.unlink(), 'eight inventory paths')
    def test_eight_source(self): self.mutate(self.eight, audit.SOURCE, lambda p, b: p.write_bytes(b + b'x'), 'source transformation bytes')
    def test_wrong_declaration(self): self.mutate(self.eight, audit.SOURCE, lambda p, b: p.write_bytes(b.replace(audit.NEW, b'ENTRY void tsl9_state_leaf_entry_10408(void);')), 'source transformation bytes')
    def test_extra_src(self): self.mutate(self.eight, 'src/native/receive/extra.c', lambda p, b: p.write_bytes(b'x'), 'eight inventory paths')
    def test_nonfinite(self): self.mutate(self.eight, audit.MANIFEST, lambda p, b: p.write_bytes(b.replace(b'{', b'{"x":NaN,', 1)), 'non-JSON constant')
    def test_empty_directory(self):
        p = self.eight / 'src/reference/v4160'
        p.rmdir()
        try:
            with self.assertRaisesRegex(ValueError, 'directory inventory paths'): audit.compare(self.base, self.eight, self.expected)
        finally: p.mkdir()
    def test_readonly_attribute(self):
        p = self.eight / audit.LEAF
        p.chmod(0o444)
        try:
            with self.assertRaisesRegex(ValueError, 'file attributes'): audit.compare(self.base, self.eight, self.expected)
        finally: p.chmod(0o666)
    def test_eight_nonallowed(self): self.mutate(self.eight, 'scripts/README-download-firmware.md', lambda p, b: p.write_bytes(b + b'x'), 'nonallowlisted bytes')
    def test_extra_support_replace(self): self.mutate(self.eight, audit.SUPPORT, lambda p, b: p.write_bytes(b + b'\nlen(files) != 181\n'), 'support bytes')
    def test_extra_aggregate_replace(self): self.mutate(self.eight, audit.AGGREGATE, lambda p, b: p.write_bytes(b + b'\nif len(objects) != 148:\n'), 'aggregate bytes')
    def test_manifest_wrong_field(self):
        def change(p, b):
            d = json.loads(b); d['native_units'][-1]['name'] = 'wrong'; p.write_text(json.dumps(d))
        self.mutate(self.eight, audit.MANIFEST, change, 'manifest fields/order')
    def test_manifest_duplicate_record(self):
        def change(p, b):
            d = json.loads(b); d['files'].append(d['files'][-1]); p.write_text(json.dumps(d))
        self.mutate(self.eight, audit.MANIFEST, change, 'manifest duplicate: destination')
    def test_manifest_duplicate_key(self): self.mutate(self.eight, audit.MANIFEST, lambda p, b: p.write_bytes(b.replace(b'{', b'{"x":1,"x":2,', 1)), 'duplicate JSON key')
    def test_leaf(self): self.mutate(self.eight, audit.LEAF, lambda p, b: p.write_bytes(b + b'x'), 'leaf bytes')
    def test_symlink(self):
        p = self.eight / 'extra-link'
        try:
            try: p.symlink_to(self.eight / audit.LEAF)
            except OSError: self.skipTest('symlink privilege unavailable')
            with self.assertRaisesRegex(ValueError, 'symlink/reparse'): audit.compare(self.base, self.eight, self.expected)
        finally: p.unlink(missing_ok=True)

if __name__ == '__main__': unittest.main()
