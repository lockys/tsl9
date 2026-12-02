#!/usr/bin/env python3
"""Rebuild and test immutable source pins; also usable under python -O."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FLAGS = ['-I', '-B'] + (['-O'] if not __debug__ else [])


def launch(script, env=None):
    return subprocess.run([sys.executable, *FLAGS, str(script)], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300, env=env)


class TestReplay(unittest.TestCase):
    def test_actual_build_and_negatives(self):
        p = launch(HERE/'verify.py')
        self.assertEqual(p.returncode, 0, p.stderr.decode(errors='replace'))
        result = json.loads(p.stdout)
        self.assertTrue(result['completed'])
        self.assertEqual(len(result['adapters']), 6)
        self.assertEqual({(x['mode'], x['profile']) for x in result['adapters']},
                         {(mode, profile) for mode in ('c', 'cpp') for profile in
                          ('formal', 'nonformal-unfixed', 'nonformal-no-sibling-unfixed-ra-sp')})
        self.assertEqual([x['mode'] for x in result['store_only_leaves']], ['c','cpp'])
        for x in result['store_only_leaves']:
            self.assertEqual(x['object'], '2305b5008280')
            self.assertEqual(x['call_relocations'], 0)
            self.assertFalse(x['provider_retained'])
        for x in result['adapters']:
            self.assertEqual(x['provider_final'], '170500201305b51c8280')
            self.assertEqual(x['target'], '0xbd46')
            self.assertEqual(x['relocation']['type'], 19)
            self.assertFalse(x['exact_18'])
            self.assertEqual(x['negative_tests'], ['raw-relocation','raw-wrong-target','undefined-link','empty-ABS','named-ABS','named-undefined','BIN-byte','wrong-address','caller-byte','SHT_DYNAMIC'])
            if x['profile'] == 'nonformal-no-sibling-unfixed-ra-sp':
                self.assertEqual(x['caller_final'], '411106c62305b50097d0ffffe780e0d0b24041018280')
                self.assertEqual(x['link_rd'], 1)
            else:
                self.assertEqual(x['link_rd'], 0)
                self.assertEqual(x['caller_final'], '2305b50017d3ffff670023d1')

    def test_relative_ndk_path(self):
        env = os.environ.copy()
        try:
            env['TSL9_NDK_BIN'] = os.path.relpath(env['TSL9_NDK_BIN'])
        except ValueError:
            self.skipTest('NDK and current directory are on different drives')
        p = launch(HERE/'verify.py', env=env)
        self.assertEqual(p.returncode, 0, p.stderr.decode(errors='replace'))
        self.assertTrue(json.loads(p.stdout)['completed'])

    def test_mutated_sources_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)
            paths = [
                'experiments/v4160-f030-purec-real-bd46-next/verify.py',
                'experiments/v4160-f030-purec-real-bd46-next/candidate.c',
                'experiments/v4160-f030-purec-real-bd46-next/leaf.c',
                'experiments/v4160-f030-bd46-real-provider-release/verify.py',
                'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin',
                'experiments/tsl9-record-helpers/spec-v1.json',
                'src/source-build-manifest.json',
                'src/native/receive/record_helpers.c',
                'src/native/receive/record_continuations.c',
                'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py',
            ]
            for path in paths:
                out = dest/path; out.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(ROOT/path, out)
            verify = dest/paths[0]
            for relative in paths[1:]:
                source = dest/relative; original = source.read_bytes(); source.write_bytes(original + b'\n')
                p = launch(verify)
                self.assertNotEqual(p.returncode, 0, relative)
                self.assertTrue(b'hash' in p.stderr.lower() or b'sha-256 mismatch' in p.stderr.lower(), relative)
                self.assertEqual(p.stdout, b'')
                source.write_bytes(original)


if __name__ == '__main__':
    unittest.main(verbosity=2)
