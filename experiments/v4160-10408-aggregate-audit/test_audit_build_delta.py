#!/usr/bin/env python3
"""Mutation tests for saved manifest and build-script comparisons."""
import importlib.util
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('delta', HERE / 'audit_build_delta.py')
delta = importlib.util.module_from_spec(spec)
spec.loader.exec_module(delta)
ROOT = HERE.parents[1]
SEVEN = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree'
EIGHT = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree'
FILES = ('src/source-build-manifest.json', 'scripts/source-build-support.py',
         'scripts/verify-source-aggregate.py', delta.OWNER)


class BuildDeltaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old, self.new = Path(self.tmp.name) / 'old', Path(self.tmp.name) / 'new'
        for src, dst, files in ((SEVEN, self.old, FILES), (EIGHT, self.new, (*FILES, delta.LEAF))):
            for name in files:
                path = dst / name
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src / name, path)

    def audit(self):
        return delta.audit(self.old, self.new)

    def test_original(self):
        self.assertEqual(len(self.audit()), 2)

    def test_manifest_profile_mutation(self):
        path = self.new / FILES[0]
        data = json.loads(path.read_bytes())
        data['native_units'][-1]['profile'] += '-changed'
        path.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'unexpected manifest delta'):
            self.audit()

    def test_candidate_source_mutation(self):
        with (self.new / delta.LEAF).open('ab') as stream:
            stream.write(b'\n')
        with self.assertRaisesRegex(ValueError, 'candidate source identity'):
            self.audit()

    def test_candidate_mutation_even_if_manifest_rehashed(self):
        leaf = self.new / delta.LEAF
        leaf.write_bytes(leaf.read_bytes() + b'\n')
        path = self.new / FILES[0]
        data = json.loads(path.read_bytes())
        entry = next(x for x in data['files'] if x['destination'] == delta.LEAF)
        entry['sha256'] = hashlib.sha256(leaf.read_bytes()).hexdigest()
        path.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'candidate source identity'):
            self.audit()

    def test_build_flags_mutation(self):
        path = self.new / FILES[1]
        text = path.read_text(encoding='utf-8')
        path.write_text(text.replace("'-mrelax'", "'-mno-relax'", 1), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'unexpected source build support delta'):
            self.audit()

    def test_aggregate_guard_mutation(self):
        path = self.new / FILES[2]
        path.write_text(path.read_text(encoding='utf-8').replace('len(objects) != 148', 'len(objects) != 149'), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'unexpected aggregate script delta'):
            self.audit()


if __name__ == '__main__':
    unittest.main()
