import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import probe


class StaticCallTests(unittest.TestCase):
    def test_evidence(self):
        result = probe.evaluate()
        self.assertFalse(result['passed'])
        ev = result['evidence']
        self.assertIsNotNone(ev, result)
        self.assertEqual(ev['reference_call'], {'pc': 0x146a8, 'raw': 'ef803fe4', 'instruction': 'jal ra', 'displacement': -29118, 'target': 0xd4ea, 'return_pc': 0x146ac})
        self.assertEqual(ev['caller_function'], 'tsl9_ota_dispatch_1467a')
        self.assertEqual(ev['leaf_function'], 'tsl9_state_leaf_entry_d4ea')

    def test_guarded_instruction_and_pc(self):
        raw = bytes.fromhex('ef803fe4')
        for bit in range(32):
            changed = (int.from_bytes(raw, 'little') ^ (1 << bit)).to_bytes(4, 'little')
            with self.subTest(bit=bit), self.assertRaises(ValueError):
                probe.decode_call(changed, 0x146a8)
        with self.assertRaises(ValueError):
            probe.decode_call(raw, 0x146aa)

    def test_actual_mutations_and_failure_safe_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in probe.PINS:
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes((probe.ROOT / name).read_bytes())
            self.assertIsNotNone(probe.evaluate(root)['evidence'])
            for name in probe.PINS:
                path = root / name
                original = path.read_bytes()
                # Mutate the actual relevant source call/definition, or reference instruction.
                if name == probe.CALLER:
                    changed = original.replace(probe.CALL_TEXT, probe.CALL_TEXT.replace(b'd4ea', b'd4eb'), 1)
                elif name == probe.LEAF:
                    changed = original.replace(probe.LEAF_TEXT, probe.LEAF_TEXT.replace(b'1412u', b'1413u'), 1)
                else:
                    changed = bytearray(original)
                    changed[0x146a8 - 0x8000] ^= 1
                    changed = bytes(changed)
                self.assertNotEqual(original, changed)
                path.write_bytes(changed)
                reads = []
                real_read = Path.read_bytes
                def tracked(p):
                    reads.append(p)
                    return real_read(p)
                with patch.object(Path, 'read_bytes', tracked):
                    result = probe.evaluate(root)
                self.assertIsNone(result['evidence'])
                self.assertIn('identity drift: ' + name, result['errors'])
                for input_name in probe.PINS:
                    self.assertEqual(reads.count(root / input_name), 2)
                path.write_bytes(original)
            for name in probe.PINS:
                real_read = Path.read_bytes
                counts = {}
                def changing(p):
                    value = real_read(p)
                    counts[p] = counts.get(p, 0) + 1
                    return value + b'x' if p == root / name and counts[p] == 2 else value
                with patch.object(Path, 'read_bytes', changing):
                    result = probe.evaluate(root)
                self.assertIsNone(result['evidence'])
                self.assertIn('post snapshot changed: ' + name, result['errors'])
                self.assertTrue(all(counts[root / n] == 2 for n in probe.PINS))

    def test_cli(self):
        for flags in (['-B'], ['-O', '-B']):
            process = subprocess.run([sys.executable, *flags, str(Path(probe.__file__))], capture_output=True, text=True)
            self.assertEqual(process.returncode, 1, process.stderr)
            output = json.loads(process.stdout)
            self.assertFalse(output['passed'])
            self.assertIsNotNone(output['evidence'], output)


if __name__ == '__main__':
    unittest.main()
