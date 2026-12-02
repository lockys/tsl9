#!/usr/bin/env python3
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import source_backed_counter as probe

SCRIPT = Path(__file__).with_name('source_backed_counter.py')
TOOLS = Path(os.environ.get('TSL9_TOOL_DIR',
    'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'))


class SourceBackedCounter(unittest.TestCase):
    def test_cli(self):
        proc = subprocess.run([sys.executable, '-B', str(SCRIPT), '--tool-dir', str(TOOLS)],
                              capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertTrue(report['passed'])
        self.assertFalse(report['flashable'])
        self.assertFalse(report['aggregate_105c4_connected'])
        self.assertEqual([r['mode'] for r in report['results']], ['c', 'cpp'])
        self.assertTrue(all(r['alias_section_backed'] and r['target'] == '0x1ab48' for r in report['results']))

    def test_real_object_negative_controls(self):
        for mode in ('c', 'cpp'):
            for control, message in (('missing', 'symbol not found: tsl9_input_counter_read_window_1ab48'),
                                     ('offset', 'placed section-backed alias'),
                                     ('tamper', 'provider BIN mismatch')):
                with self.subTest(mode=mode, control=control), tempfile.TemporaryDirectory() as tmp:
                    with self.assertRaisesRegex(ValueError, message):
                        probe.verify(TOOLS, mode, Path(tmp), control)

    def test_reference_bin_mutations_fail_closed(self):
        reference = probe.BIN.read_bytes()
        mutated = bytearray(reference)
        mutated[0] ^= 1  # Outside both compared windows.
        for mode in ('c', 'cpp'):
            for contents, message in ((mutated, 'BIN SHA-256 mismatch'),
                                      (reference + b'\x00', 'BIN length mismatch')):
                with self.subTest(mode=mode, message=message), tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / 'reference.bin'
                    path.write_bytes(contents)
                    with mock.patch.object(probe, 'BIN', path), self.assertRaisesRegex(ValueError, message):
                        probe.verify(TOOLS, mode, Path(tmp))

    def test_missing_tools_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run([sys.executable, '-B', str(SCRIPT), '--tool-dir', tmp],
                                  capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 1)
            report = json.loads(proc.stdout)
            self.assertFalse(report['passed'])
            self.assertFalse(report['flashable'])


if __name__ == '__main__':
    unittest.main()
