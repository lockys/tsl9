import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ledger', HERE / 'ledger.py')
ledger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger)


def fixture(root):
    data = bytearray(76800)
    for pc, raw, *_ in ledger.EXPECTED:
        raw = bytes.fromhex(raw)
        data[pc - 0x8000:pc - 0x8000 + len(raw)] = raw
    contents = {ledger.BIN: bytes(data), ledger.SOURCE: ledger.BLOCK.encode()}
    pins = {}
    for name, content in contents.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        pins[name] = (len(content), hashlib.sha256(content).hexdigest())
    return pins, data


class LedgerTests(unittest.TestCase):
    def test_actual_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pins, _ = fixture(root)
            script = root / 'experiments' / 'case' / 'ledger.py'
            script.parent.mkdir(parents=True)
            # Run the real CLI entry point against isolated synthetic inputs.
            text = (HERE / 'ledger.py').read_text(encoding='utf-8')
            text = text.replace('BLOCK = ', 'PINS = ' + repr(pins) + '\nBLOCK = ', 1)
            script.write_text(text, encoding='utf-8')
            for optimized in (False, True):
                for args in ([], ['--bogus'], ['--fail']):
                    cmd = [sys.executable] + (['-O'] if optimized else []) + [str(script)] + args
                    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    result = json.loads(proc.stdout)
                    self.assertIs(result['passed'], False)
                    self.assertEqual(result['bounded_passed'], not args)
                    self.assertEqual(len(result['pre_pins']), 2)
                    self.assertEqual(result['pre_pins'], result['post_pins'])
                    if args:
                        self.assertEqual(result['records'], [])
                        self.assertEqual(result['mutations_rejected'], {})

    def test_drift_and_independent_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pins, _ = fixture(root)
            with mock.patch.object(ledger, 'ROOT', root), mock.patch.object(ledger, 'PINS', pins):
                original = ledger.check_records
                def drift(data):
                    records = original(data)
                    (root / ledger.SOURCE).write_text('changed', encoding='utf-8')
                    return records
                with mock.patch.object(ledger, 'check_records', side_effect=drift):
                    result = ledger.run()
                self.assertFalse(result['bounded_passed'])
                self.assertEqual(result['records'], [])
                self.assertEqual(result['mutations_rejected'], {})
                self.assertTrue(result['pre_pins'][ledger.SOURCE]['ok'])
                self.assertFalse(result['post_pins'][ledger.SOURCE]['ok'])
                self.assertTrue(result['post_pins'][ledger.BIN]['ok'])
                (root / ledger.BIN).unlink()
                result = ledger.run(invalid_args=['--bad'])
                self.assertEqual(set(result['pre_pins']), set(pins))
                self.assertEqual(set(result['post_pins']), set(pins))
                self.assertFalse(result['pre_pins'][ledger.BIN]['ok'])
                self.assertFalse(result['pre_pins'][ledger.SOURCE]['ok'])

    def test_semantic_bit_negatives(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, data = fixture(Path(tmp))
            self.assertEqual(len(ledger.check_records(data)), 7)
            for pc, byte, mask in [(0x14056, 0, 4), (0x14058, 0, 4),
                                   (0x14058, 1, 2), (0x14058, 1, 0x20),
                                   (0x14062, 2, 0x10), (0x14062, 0, 4)]:
                changed = bytearray(data)
                changed[pc - 0x8000 + byte] ^= mask
                with self.subTest(pc=pc, byte=byte, mask=mask):
                    with self.assertRaises(ValueError):
                        ledger.check_records(changed)


if __name__ == '__main__':
    unittest.main()
