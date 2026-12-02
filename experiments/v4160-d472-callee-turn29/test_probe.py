import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import probe


class TestProbe(unittest.TestCase):
    def test_reference(self):
        result = probe.evaluate()
        self.assertFalse(result['passed'])
        self.assertTrue(result['checks_passed'], result)
        ev = result['evidence']
        self.assertEqual((ev['call']['raw'], ev['call']['rd'], ev['call']['target'], ev['call']['return_pc']), ('ef801fdb', 1, 0xd472, 0x146c6))
        self.assertEqual([i['raw'] for i in ev['instructions']], ['17f5ff1f', '035505af', '8280'])
        self.assertEqual([i['op'] for i in ev['instructions']], ['auipc', 'lhu', 'c.jr'])
        self.assertEqual((ev['lhu_address'], ev['end_exclusive']), (0x2000bf62, 0xd47c))
        self.assertEqual(ev['c_jr_target'], '(x1 + 0) & 0xfffffffe')
        self.assertEqual(probe.c_jr_target(0x146c7), 0x146c6)
        self.assertEqual(probe.c_jr_target(0x146c6), 0x146c6)

    def test_all_instruction_bits_rejected(self):
        ref = (probe.ROOT / probe.REF).read_bytes()
        for pc, length in ((probe.CALL, 4), (probe.ENTRY, 4), (probe.ENTRY + 4, 4), (probe.ENTRY + 8, 2)):
            for bit in range(length * 8):
                changed = bytearray(ref)
                changed[pc - probe.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.subTest(pc=hex(pc), bit=bit):
                    with self.assertRaises((ValueError, KeyError)):
                        probe.analyze(changed)

    def test_drift_and_no_leakage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in (probe.REF, probe.SOURCE):
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes((probe.ROOT / name).read_bytes())
            for name in (probe.REF, probe.SOURCE):
                p = root / name
                original = p.read_bytes()
                p.write_bytes(original + b'x')
                result = probe.evaluate(root)
                self.assertFalse(result['checks_passed'])
                self.assertIsNone(result['evidence'])
                p.write_bytes(original)
                read = Path.read_bytes
                counts = {}
                def changing(path):
                    data = read(path)
                    counts[path] = counts.get(path, 0) + 1
                    return data + b'x' if path == p and counts[path] == 2 else data
                with patch.object(Path, 'read_bytes', changing):
                    result = probe.evaluate(root)
                self.assertFalse(result['checks_passed'])
                self.assertIsNone(result['evidence'])
                self.assertIn('changed during analysis', result['error'])

    def test_analysis_failure_does_not_leak(self):
        with patch.object(probe, 'analyze', side_effect=ValueError('bad instruction')):
            result = probe.evaluate()
        self.assertFalse(result['checks_passed'])
        self.assertIsNone(result['evidence'])

    def test_truncated_and_cli(self):
        for data in (b'', b'\x17', b'\x17\xf5'):
            with self.assertRaises(ValueError):
                probe.decode(data, probe.ENTRY)
        for flags in (['-B'], ['-O', '-B']):
            proc = subprocess.run([sys.executable, *flags, probe.__file__], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertFalse(json.loads(proc.stdout)['passed'])
            self.assertTrue(json.loads(proc.stdout)['checks_passed'])


if __name__ == '__main__':
    unittest.main()
