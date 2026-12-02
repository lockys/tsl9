import sys
if not sys.flags.isolated or not sys.dont_write_bytecode:
    sys.exit('Run with Python -I -B or -I -OB')

import contextlib
import io
import json
import runpy
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

FILE = Path(__file__).with_name('proof.py')
P = runpy.run_path(str(FILE))

class Tests(unittest.TestCase):
    def test_cli_modes(self):
        for flags in (('-I', '-B'), ('-I', '-OB')):
            proc = subprocess.run([sys.executable, *flags, str(FILE)], capture_output=True, text=True)
            r = json.loads(proc.stdout)
            self.assertEqual(proc.returncode, 1)
            self.assertFalse(r['passed'])
            self.assertFalse(r['global_passed'])
            self.assertTrue(r['local_checks_passed'], r)
            self.assertEqual(r['pre'], r['post'])
            self.assertEqual(r['analysis']['slot'], '0x4003c')
            self.assertEqual(r['analysis']['table_base'], '0x1a638')
            self.assertEqual(len(r['analysis']['direct_mutations']), 5)

    def test_actual_mutations_fail_analysis(self):
        _, b = P['snapshot']()
        for pc, kind, expected in P['SITES']:
            altered = bytearray(b)
            altered[pc-P['BASE']] ^= 4 if kind == 'cr' else 0x80
            with self.subTest(pc=hex(pc)), self.assertRaises(ValueError):
                P['analyze'](altered)

    def test_scan_positive_and_negative(self):
        # lui x5,0x40; sw x6,60(x5), then change base register.
        raw = bytes.fromhex('b702040023ae6202')
        self.assertEqual(len(P['scan_adjacent_lui_store'](raw)), 1)
        changed = bytearray(raw)
        changed[5] ^= 0x80
        self.assertEqual(P['scan_adjacent_lui_store'](changed), [])

    def test_changed_post_fails_closed(self):
        before, data = P['snapshot']()
        after = dict(before)
        after['source'] = dict(before['source'], sha256='0'*64)
        out = io.StringIO()
        with patch.dict(P['main'].__globals__, {'snapshot': iter([(before, data), (after, data)]).__next__}), contextlib.redirect_stdout(out):
            self.assertEqual(P['main'](), 1)
        r = json.loads(out.getvalue())
        self.assertFalse(r['local_checks_passed'])
        self.assertIn('differ', r['post_error'])

if __name__ == '__main__':
    unittest.main()
