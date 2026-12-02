import copy
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import tempfile
import unittest
from unittest import mock

import probe


class ProbeTests(unittest.TestCase):
    def test_manifest_unit_guard(self):
        manifest = json.loads(probe.MANIFEST.read_bytes())
        expected = probe.profile(manifest)
        self.assertEqual(expected['c'][0], '--target=riscv32-unknown-elf')
        altered = copy.deepcopy(manifest)
        next(u for u in altered['native_units'] if u['curated_unit'] == 'src/native/receive/state_leaf_reads.c')['profile'] = 'other'
        with self.assertRaisesRegex(ValueError, 'formal unit identity'):
            probe.profile(altered)
        altered = copy.deepcopy(manifest)
        next(f for f in altered['files'] if f['destination'] == 'src/native/receive/state_leaf_reads.c')['sha256'] = 'bad'
        with self.assertRaisesRegex(ValueError, 'formal file identity'):
            probe.profile(altered)

    def test_leaf_symbol_identity_mutations(self):
        # Minimal symbol/string tables for the symbol guard, not a complete ELF.
        data = bytearray(512)
        struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, bytes(16), 2, 243, 1, 0, 0, 64, 0, 52, 0, 0, 40, 3, 0)
        struct.pack_into('<10I', data, 64 + 40, 0, 2, 0, 0, 200, 16, 2, 0, 4, 16)
        struct.pack_into('<10I', data, 64 + 80, 0, 3, 0, 0, 240, 6, 0, 0, 1, 0)
        data[240:246] = b'\0leaf\0'
        struct.pack_into('<IIIBBH', data, 200, 1, 0xd472, 10, 0x12, 0, 7)
        probe.validate_leaf_symbol(data, 7, 10)
        for offset, value, fmt in ((204, 0xd474, '<I'), (208, 8, '<I'),
                                   (212, 0x10, '<B'), (213, 2, '<B'), (214, 8, '<H')):
            bad = bytearray(data)
            struct.pack_into(fmt, bad, offset, value)
            with self.assertRaisesRegex(ValueError, 'leaf symbol identity'):
                probe.validate_leaf_symbol(bad, 7, 10)
        bad = bytearray(data)
        struct.pack_into('<I', bad, 64 + 40 + 20, 32)
        bad[216:232] = bad[200:216]
        with self.assertRaisesRegex(ValueError, 'leaf symbol identity'):
            probe.validate_leaf_symbol(bad, 7, 10)

    def test_missing_tools_fail_closed(self):
        # This end-to-end test requires all real pinned inputs to be present.
        with tempfile.TemporaryDirectory(prefix='d472-missing-tool-') as directory:
            missing = Path(directory) / 'missing-tool-directory'
            env = dict(os.environ, TSL9_NDK_BIN=str(missing))
            p = subprocess.run([sys.executable, '-B', str(Path(probe.__file__))], env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(p.returncode, 1)
            result = json.loads(p.stdout)
            self.assertEqual(result['status'], 'ERROR_FAIL_CLOSED')
            self.assertFalse(result['passed'])
            self.assertIn('clang.exe', result['error'])
            self.assertIn('missing-tool-directory', result['error'])

    def test_input_digest_mismatch_fails_before_subprocess(self):
        with tempfile.TemporaryDirectory(prefix='d472-digest-test-') as directory:
            fixture = Path(directory) / 'fixture'
            fixture.write_bytes(b'changed input')
            with mock.patch.object(probe, 'PINS', {fixture: '0' * 64}), mock.patch.object(probe.subprocess, 'run') as run:
                with self.assertRaisesRegex(ValueError, 'input digest mismatch'):
                    probe.main()
                run.assert_not_called()

    def test_command_failure_reports_exit_and_stderr(self):
        with tempfile.TemporaryDirectory(prefix='d472-command-test-') as directory:
            with self.assertRaisesRegex(RuntimeError, r'(?s)command failed \(7\).*marker'):
                probe.command([sys.executable, '-c', 'import sys; sys.stderr.write("marker"); sys.exit(7)'], directory, dict(os.environ))

    def test_actual_run(self):
        p = subprocess.run([sys.executable, '-B', str(Path(probe.__file__))], capture_output=True, text=True, timeout=90)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
        self.assertFalse(result['passed'])
        self.assertEqual(result['reference_hex'], '17f5ff1f035505af8280')
        self.assertEqual([r['language'] for r in result['cases']], ['c', 'cpp'])
        flags = probe.profile(json.loads(probe.MANIFEST.read_bytes()))
        for r in result['cases']:
            self.assertEqual(r['compile_flags'], flags[r['language']])
            self.assertEqual(r['nominal_hex'], '37c50020035525f68280')
            self.assertFalse(r['nominal_matches_reference'])
            self.assertEqual(r['plus_2_hex'], '37c50020035545f68280')
            self.assertFalse(r['plus_2_matches_reference'])


if __name__ == '__main__':
    unittest.main()
