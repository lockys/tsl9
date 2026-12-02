#!/usr/bin/env python3
"""Negative cases against actual baseline and isolated copies, not firmware execution."""
import importlib.util
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

probe = load(HERE / 'probe.py', 'build_probe')
audit = probe.load(probe.AUDIT, '887639723507e8f1e940ad4e54b5e63ecd66951df27fe37ffb32366adea15d34', 'audit')
prep = probe.load(probe.PREP, '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d', 'prep')

class Negatives(unittest.TestCase):
    def test_wrong_baseline_hash(self):
        with tempfile.TemporaryDirectory(prefix='v4160-negative-base-') as tmp:
            base = Path(tmp) / 'tree'
            shutil.copytree(audit.BASE, base)
            source = base / audit.SOURCE
            source.write_bytes(source.read_bytes() + b'\n')
            with self.assertRaisesRegex(ValueError, 'baseline inventory bytes'):
                audit.compare(base, audit.EIGHT, audit.pins())

    def test_duplicate_block(self):
        raw = prep.baseline_source()
        with self.assertRaisesRegex(ValueError, '10402 original block count'):
            prep.transform(raw + prep.OLD)

    def test_signed_leaf(self):
        raw = prep.baseline_source()
        with self.assertRaisesRegex(ValueError, 'leaf target must be volatile unsigned short'):
            prep.validate_candidate(raw, prep.transform(raw), prep.LEAF.replace(b'volatile unsigned short', b'volatile signed short'))

    def test_extra_path(self):
        with tempfile.TemporaryDirectory(prefix='v4160-negative-') as tmp:
            tree = Path(tmp) / 'tree'
            shutil.copytree(audit.EIGHT, tree)
            (tree / 'extra').write_bytes(b'extra')
            with self.assertRaisesRegex(ValueError, 'eight inventory paths'):
                audit.compare(audit.BASE, tree, audit.pins())

if __name__ == '__main__': unittest.main()
