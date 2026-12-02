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
        ev = result['evidence']
        self.assertEqual([i['op'] for i in ev['instructions']], ['auipc', 'lhu', 'c.jr'])
        self.assertEqual(ev['end_exclusive'], 0xd4f4)
        self.assertEqual(ev['instructions'][1]['memory']['address'], 0x2000bf66)
        self.assertEqual((ev['call']['target'], ev['call']['return_pc'], ev['call']['rd']), (0xd4ea, 0x146ac, 1))
        self.assertTrue(ev['call_target_matches_entry'])

    def test_real_bit_mutations(self):
        def flip(raw, bit):
            return (int.from_bytes(bytes.fromhex(raw), 'little') ^ (1 << bit)).to_bytes(len(raw)//2, 'little')
        cases = [
            ('17f5ff1f', 7, 'rd', 11),
            ('17f5ff1f', 12, 'immediate', 536862720),
            ('0355c5a7', 7, 'rd', 11),
            ('0355c5a7', 15, 'rs1', 11),
            ('0355c5a7', 20, 'immediate', -1411),
            ('8280', 7, 'rs1', 0),  # reserved C.JR x0, reject
            ('ef803fe4', 7, 'rd', 0),
            ('ef803fe4', 21, 'target', 0xd4e8),
        ]
        for raw, bit, field, expected in cases:
            with self.subTest(raw=raw, bit=bit):
                data = flip(raw, bit)
                if raw == '8280':
                    with self.assertRaises(ValueError):
                        probe.decode(data, 0xd4f2)
                else:
                    pc = 0x146a8 if raw.startswith('ef') else 0xd4ea
                    self.assertEqual(probe.decode(data, pc)[field], expected)
        with self.assertRaises(ValueError):
            probe.decode(flip('0355c5a7', 12), 0xd4ee)
        with self.assertRaises(ValueError):
            probe.decode(b'\x17\xf5', 0xd4ea)

    def test_drift_and_post_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in (probe.REF, probe.SOURCE):
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes((probe.ROOT / name).read_bytes())
            for name in (probe.REF, probe.SOURCE):
                path = root / name
                original = path.read_bytes()
                path.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
                result = probe.evaluate(root)
                self.assertFalse(result['passed'])
                self.assertIsNone(result['evidence'])
                path.write_bytes(original)
            original_read = Path.read_bytes
            counts = {}
            for name in (probe.REF, probe.SOURCE):
                counts.clear()
                target = root / name
                def changing(path):
                    value = original_read(path)
                    counts[path] = counts.get(path, 0) + 1
                    return value + b'x' if path == target and counts[path] == 2 else value
                with patch.object(Path, 'read_bytes', changing):
                    result = probe.evaluate(root)
                self.assertIsNone(result['evidence'])
                self.assertIn('changed during analysis', result['error'])

    def test_cli_normal_and_optimized(self):
        script = Path(probe.__file__)
        for flags in (['-B'], ['-O', '-B']):
            proc = subprocess.run([sys.executable, *flags, str(script)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertFalse(json.loads(proc.stdout)['passed'])


if __name__ == '__main__':
    unittest.main()
