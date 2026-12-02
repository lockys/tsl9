import contextlib
import io
import json
import runpy
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import ledger


class LedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ledger.BIN.read_bytes()
        cls.source = ledger.SOURCE.read_bytes()

    def test_fixed_records(self):
        self.assertEqual(ledger.validate(self.data, self.source), ledger.EXPECTED)
        self.assertEqual(ledger.EXPECTED[-1][0] + ledger.EXPECTED[-1][6], 0x8a56)

    def test_every_window_bit_mutation_rejected(self):
        for offset in range(ledger.START - ledger.BASE, ledger.END - ledger.BASE):
            for bit in range(8):
                b = bytearray(self.data)
                b[offset] ^= 1 << bit
                with self.subTest(offset=offset, bit=bit), self.assertRaises(ValueError):
                    ledger.validate(bytes(b), self.source)

    def test_source_each_line_and_quote_mutations(self):
        for line in ledger.BLOCK.splitlines():
            if '"' not in line:
                continue
            mutated = self.source.replace(line.encode(), line.replace('"', "'", 1).encode(), 1)
            self.assertNotEqual(mutated, self.source)
            with self.subTest(line=line), self.assertRaises(ValueError):
                ledger.validate(self.data, mutated)
        with self.assertRaises(ValueError):
            ledger.validate(self.data, self.source.replace(b'72(sp)', b'76(sp)', 1))

    def test_signed_width_and_reserved(self):
        self.assertEqual(ledger.signed(0x20, 6), -32)
        self.assertEqual(ledger.signed(0x800, 12), -2048)
        self.assertEqual(ledger.signed(0x100000, 21), -1048576)
        for raw in (b'', b'\x03\x00', b'\x00\x00', b'\x02\x00'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                ledger.decode(raw, 0)

    def test_all_inputs_checked_after_failure(self):
        original = Path.read_bytes
        calls = []
        def read(path):
            calls.append(path)
            data = original(path)
            return b'bad' if path == ledger.BIN else data
        with patch.object(Path, 'read_bytes', read):
            result = ledger.run()
        self.assertFalse(result['ok'])
        self.assertEqual(calls, [ledger.BIN, ledger.SOURCE, ledger.BIN, ledger.SOURCE])
        self.assertTrue(any('pre pin' in e for e in result['errors']))
        self.assertTrue(any('post pin' in e for e in result['errors']))

    def test_run_bounded_success_not_global(self):
        result = ledger.run()
        self.assertTrue(result['ok'])
        self.assertTrue(result['bounded_passed'])
        self.assertFalse(result['passed'])
        self.assertEqual(result['records'], ledger.EXPECTED)

    def test_cli_default_and_unknown(self):
        script = str(Path(ledger.__file__).resolve())
        for optimization in ([], ['-O']):
            for args in ([], ['--secret-input=do-not-echo']):
                with self.subTest(optimization=optimization, args=args):
                    p = subprocess.run([sys.executable, '-B', *optimization, script, *args],
                                       capture_output=True, text=True)
                    self.assertEqual(p.returncode, 1, p.stderr)
                    result = json.loads(p.stdout)
                    self.assertFalse(result['ok'])
                    self.assertFalse(result['passed'])
                    self.assertEqual(result['bounded_passed'], not args)
                    if args:
                        self.assertNotIn('do-not-echo', p.stdout + p.stderr)
                        self.assertEqual(result['errors'], ['unsupported arguments'])
                        for field in ('records', 'inputs', 'outputs_before_call', 'jal_target'):
                            self.assertIsNone(result[field])
                    else:
                        self.assertEqual(result['records'], [list(row) for row in ledger.EXPECTED])
                        self.assertEqual(result['errors'], [])

    def test_cli_false_exit_one(self):
        script = Path(ledger.__file__).resolve()
        code = ("from pathlib import Path; import runpy; "
                "old=Path.read_bytes; "
                "Path.read_bytes=lambda p: b'bad' if p.name.endswith('decoded.bin') else old(p); "
                "runpy.run_path(%r, run_name='__main__')" % str(script))
        p = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1, p.stderr)
        result = json.loads(p.stdout)
        self.assertFalse(result['ok'])
        self.assertFalse(result['passed'])
        self.assertFalse(result['bounded_passed'])
        for field in ('records', 'inputs', 'outputs_before_call', 'jal_target'):
            self.assertIsNone(result[field])


if __name__ == '__main__':
    unittest.main()
