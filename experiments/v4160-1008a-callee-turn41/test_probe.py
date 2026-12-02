import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('probe', HERE / 'probe.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class Tests(unittest.TestCase):
    def test_actual(self):
        self.assertTrue(p.run()['static_checks_passed'])

    def test_real_encoding_mutations(self):
        data = p.BIN.read_bytes()
        source = p.SOURCE.read_bytes()
        cases = [(0x14716, 0x80, ('jal', 0, 0x1008a, 4), 'caller fields'),
                 (0x1008a, 0x80, ('auipc', 14, 0x1fffc000, 4), 'callee fields at 0x1008a'),
                 (0x1008e, 0x80, ('addi', 14, 15, -226, 4), 'callee fields at 0x1008e'),
                 (0x10092, 4, ('c.lw', 11, 15, 0, 2), 'callee fields at 0x10092'),
                 (0x10094, 0x80, ('c.jr', 0, 2), 'reserved c.jr')]
        for pc, mask, expected, reason in cases:
            with self.subTest(pc=pc):
                changed = bytearray(data)
                changed[pc-p.BASE] ^= mask
                if reason != 'reserved c.jr':
                    self.assertEqual(p.decode(changed[pc-p.BASE:pc-p.BASE+4], pc), expected)
                with self.assertRaisesRegex(ValueError, reason):
                    p.validate(changed, source)
        with self.assertRaisesRegex(ValueError, 'unsupported compressed instruction'):
            p.decode(b'\x00\x00', 0x1008a)
        with self.assertRaisesRegex(ValueError, 'truncated instruction'):
            p.decode(b'\x97', 0x1008a)
        with self.assertRaisesRegex(ValueError, 'source caller marker'):
            p.validate(data, source.replace(b'__tsl9v4160_call_1008a', b'__tsl9v4160_call_1008b'))

    def test_independent_snapshots_and_failures(self):
        from unittest.mock import patch
        original = Path.read_bytes
        data = {path: original(path) for path in p.PINS}

        def exercise(outcomes):
            calls = []
            def read(path):
                calls.append(path)
                outcome = outcomes[path].pop(0)
                if isinstance(outcome, Exception):
                    raise outcome
                return outcome
            with patch.object(Path, 'read_bytes', read), patch.object(p, 'validate') as validate:
                report = p.run()
            self.assertEqual(calls, list(p.PINS) * 2)
            self.assertFalse(report['passed'])
            self.assertFalse(report['static_checks_passed'])
            self.assertIsNone(report['instructions'])
            validate.assert_not_called()
            return report['error']

        error = exercise({p.BIN: [b'wrong', data[p.BIN]],
                          p.SOURCE: [data[p.SOURCE], data[p.SOURCE]]})
        self.assertIn('pre pin ' + p.BIN.name, error)
        self.assertIn('post drift ' + p.BIN.name, error)
        self.assertNotIn(p.SOURCE.name, error)

        error = exercise({p.BIN: [OSError('pre read failed'), b'wrong'],
                          p.SOURCE: [data[p.SOURCE], OSError('post read failed')]})
        for message in ('pre read failed', 'post pin ' + p.BIN.name,
                        'no comparable pre ' + p.BIN.name, 'post read failed'):
            self.assertIn(message, error)
        self.assertNotIn('post drift ' + p.BIN.name, error)

        error = exercise({p.BIN: [b'wrong', data[p.BIN]],
                          p.SOURCE: [data[p.SOURCE], OSError('source post failed')]})
        self.assertIn('post drift ' + p.BIN.name, error)
        self.assertIn('source post failed', error)

    def test_cli_both_modes_and_failure(self):
        for optimize in ([], ['-O']):
            cmd = [sys.executable, '-B'] + optimize + [str(HERE / 'probe.py')]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            report = json.loads(result.stdout)
            self.assertFalse(report['passed'])
            self.assertTrue(report['static_checks_passed'])
        from unittest.mock import patch
        with patch.object(p, 'validate', side_effect=ValueError('injected')):
            report = p.run()
        self.assertFalse(report['passed'])
        self.assertEqual(report['error'], 'injected')


if __name__ == '__main__':
    unittest.main()
