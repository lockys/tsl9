import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('probe', HERE / 'probe.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class Tests(unittest.TestCase):
    def test_actual_and_edges(self):
        report = p.run()
        self.assertTrue(report['static_checks_passed'], report['errors'])
        self.assertFalse(report['passed'])
        self.assertEqual([p.return_address(x) for x in (0, 1, 0xffffffff)], [0, 0, 0xfffffffe])
        for x in (-1, 0x100000000, True, '1'):
            with self.assertRaises(ValueError):
                p.return_address(x)

    def test_actual_bit_mutations(self):
        data, source = p.BIN.read_bytes(), p.SOURCE.read_bytes()
        expected = [(0x8a56, 4, ('addi', 15, 0, 1039, 4)),
                    (0x8a5a, 4, ('bltu', 15, 13, 274, 0x8b6c, 4)),
                    (0x8b6c, 2, ('c.jr', 1, 2))]
        for pc, size, original in expected:
            for bit in range(size * 8):
                with self.subTest(pc=hex(pc), bit=bit):
                    changed = bytearray(data)
                    off = pc - 0x8000
                    changed[off + bit // 8] ^= 1 << (bit % 8)
                    try:
                        fields = p.decode(changed[off:off + size], pc)
                    except ValueError:
                        fields = None
                    self.assertNotEqual(fields, original)
                    with self.assertRaises(ValueError):
                        p.validate(changed, source)
        # Concrete operand/target changes, not merely byte inequality.
        for pc, bit, fields in [(0x8a56, 7, ('addi', 14, 0, 1039, 4)),
                                (0x8a5a, 15, ('bltu', 14, 13, 274, 0x8b6c, 4)),
                                (0x8a5a, 8, ('bltu', 15, 13, 272, 0x8b6a, 4)),
                                (0x8b6c, 8, ('c.jr', 3, 2))]:
            off = pc - 0x8000
            raw = bytearray(data[off:off + 4])
            raw[bit // 8] ^= 1 << (bit % 8)
            self.assertEqual(p.decode(raw, pc), fields)
        for raw in (b'', b'\x00\x00', b'\x1f\x00', b'\x93\x00'):
            with self.assertRaises(ValueError):
                p.decode(raw, 0)
        with self.assertRaisesRegex(ValueError, 'formal source return function'):
            p.validate(data, source.replace(b'volatile("ret\\n")', b'volatile("nop\\n")'))

    def test_snapshots_even_errors(self):
        original = Path.read_bytes
        raw = {path: original(path) for path in p.PINS}
        for fail_pre in (True, False):
            calls = []
            def read(path):
                calls.append(path)
                if path == p.BIN and ((len(calls) <= 2) == fail_pre):
                    raise OSError('injected read error')
                return raw[path]
            with patch.object(Path, 'read_bytes', read):
                report = p.run(['unsupported'])
            self.assertEqual(calls, list(p.PINS) * 2)
            self.assertFalse(report['static_checks_passed'])
            self.assertFalse(report['passed'])
            self.assertIn('injected read error', str(report['errors']))
            self.assertIn('arguments unsupported', str(report['errors']))
        with patch.object(p, 'validate', side_effect=ValueError('injected validation')):
            report = p.run()
        self.assertIn('injected validation', str(report['errors']))
        self.assertEqual(len(report['post']), 2)

    def test_cli(self):
        for opt in ([], ['-O']):
            for args in ([], ['bad']):
                result = subprocess.run([sys.executable, '-B'] + opt + [str(HERE / 'probe.py')] + args,
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 1)
                report = json.loads(result.stdout)
                self.assertFalse(report['passed'])
                self.assertEqual(report['static_checks_passed'], not args)


if __name__ == '__main__':
    unittest.main()
