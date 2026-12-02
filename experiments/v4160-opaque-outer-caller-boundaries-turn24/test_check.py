import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import check


class Tests(unittest.TestCase):
    def test_actual_records_and_source_guards(self):
        result = check.run()
        self.assertIs(result['passed'], False)
        self.assertIs(result['bounded_checks_passed'], True)
        self.assertEqual(len(result['records']), 4)
        self.assertEqual(result['records'][0]['walk'], {'steps': 148, 'compressed': 74, '32bit': 74})
        self.assertTrue(all(r['boundary'] == 'unresolved' for r in result['records'][1:]))
        source = {n: (check.ROOT / n).read_bytes() for n in check.PINS}
        data = source[check.BIN]
        for pc, raw, kind, rd, disp, target in check.LEADS:
            self.assertEqual(check.decode(data[pc-check.BASE:pc-check.BASE+4], pc),
                             {'pc': pc, 'bytes': raw, 'kind': kind, 'rd': rd, 'displacement': disp, 'target': target})
        for name in list(check.PINS)[1:]:
            changed = dict(source)
            changed[name] = b''
            with self.assertRaises(ValueError):
                check.inspect(data, changed)

    def test_exact_fields_mutated(self):
        sources = {n: (check.ROOT / n).read_bytes() for n in check.PINS}
        original = sources[check.BIN]
        invalid_encoding = {
            0x8a48: {0, 2, 3, 4, 5, 6},
            0x13cd2: {0, 1, 13, 14},
            0x15248: {0, 1, 13, 14},
            0x16098: {0, 1, 2, 3, 4, 5, 6},
        }
        for pc, raw, *_ in check.LEADS:
            for bit in range(len(bytes.fromhex(raw)) * 8):
                data = bytearray(original)
                data[pc-check.BASE + bit // 8] ^= 1 << (bit % 8)
                expected = ('not a complete JAL/C.J/C.JAL' if bit in invalid_encoding[pc]
                            else 'candidate field mismatch at %#x' % pc)
                with self.subTest(pc=pc, bit=bit):
                    with self.assertRaises(ValueError) as caught:
                        check.inspect(data, sources)
                    self.assertEqual(str(caught.exception), expected)

    def test_walk_and_decode_bounds(self):
        for raw in (b'', b'\x6f\x00', b'\x00\x00'):
            with self.assertRaises(ValueError):
                check.decode(raw, check.BASE)
        data = b'\x13\x00\x00\x00' + b'\x1f\x00'
        with self.assertRaises(ValueError):
            check.walk(data, check.BASE, check.BASE + 2)
        with self.assertRaises(ValueError):
            check.walk(data, check.BASE + 4, check.BASE + 6)
        with self.assertRaises(ValueError):
            check.walk(data, check.BASE + 1, check.BASE + 2)

    def test_full_pre_and_post_hash(self):
        original = Path.read_bytes
        for name in check.PINS:
            for phase in ('pre', 'post'):
                for failure in ('drift', 'exception'):
                    with self.subTest(name=name, phase=phase, failure=failure):
                        calls = [0]
                        def altered(path):
                            if path == check.ROOT / name:
                                calls[0] += 1
                                if calls[0] == (1 if phase == 'pre' else 2):
                                    if failure == 'exception':
                                        raise OSError('simulated read failure')
                                    data = original(path)
                                    # Last byte is outside every candidate instruction window.
                                    return data[:-1] + bytes([data[-1] ^ 1])
                            return original(path)

                        with patch.object(Path, 'read_bytes', altered), \
                             patch.object(check, 'inspect', wraps=check.inspect) as inspect:
                            result = check.run()
                        error = ('simulated read failure' if failure == 'exception' else
                                 'pre hash mismatch: ' + name if phase == 'pre' else
                                 'post hash mismatch')
                        self.assertEqual(result, {'passed': False, 'bounded_checks_passed': False,
                                                  'error': error})
                        self.assertEqual(inspect.call_count, 0 if phase == 'pre' else 1)

    def test_cli_normal_and_optimized(self):
        for flags in ([], ['-O']):
            p = subprocess.run([sys.executable, '-B', *flags, check.__file__], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            r = json.loads(p.stdout)
            self.assertIs(r['passed'], False)
            self.assertIs(r['bounded_checks_passed'], True)


if __name__ == '__main__':
    unittest.main()
