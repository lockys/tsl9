"""Bounded original-image check for inputs handed to the next dispatcher slice."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'experiments/v4160-dispatch-14b8c-semantic-next/verify.py'
spec = importlib.util.spec_from_file_location('dispatch_14b8c', SOURCE)
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
next_spec = importlib.util.spec_from_file_location(
    'dispatch_14b9c', ROOT / 'experiments/v4160-dispatch-14b9c-semantic-next/verify.py')
continuation = importlib.util.module_from_spec(next_spec)
next_spec.loader.exec_module(continuation)


class Handoff(unittest.TestCase):
    def test_all_byte_values(self):
        code = previous.image_code(previous.IMAGE.read_bytes())
        for s2 in (2, 0xffffffff):
            for value in range(256):
                with self.subTest(s2=s2, value=value):
                    initial = [0] * 32
                    initial[8] = 0x20001234
                    initial[18] = s2
                    regs, pc, events = previous.oracle(code, initial, value)
                    expected_pc = 0x14bb8 if value == 0 else 0x14bc0 if value == 1 else 0x14b9c
                    self.assertEqual(pc, expected_pc)
                    self.assertEqual(regs[15], value)
                    self.assertEqual(len(events), 1)
                    if value in (2, 3):
                        self.assertEqual(pc, 0x14b9c)

    def test_decoder_handoff_for_every_byte(self):
        image = previous.IMAGE.read_bytes()
        first = previous.image_code(image)
        second = continuation.image_code(image)
        for value in range(2, 256):
            with self.subTest(value=value):
                initial = [0] * 32
                initial[18] = 2
                first_regs, pc, events = previous.oracle(first, initial, value)
                self.assertEqual(pc, 0x14b9c)
                regs, pc = continuation.oracle(second, first_regs)
                self.assertEqual(pc, 0x14c50 if value == 2 else 0x14ba8 if value == 3 else 0x14098)
                self.assertEqual(regs[15], value)
                self.assertEqual(regs[14], 2 if value == 2 else 3)
                self.assertEqual(len(events), 1)

    def test_short_circuit_does_not_read(self):
        code = previous.image_code(previous.IMAGE.read_bytes())
        for s2 in (0, 1):
            initial = [0] * 32
            initial[18] = s2
            regs, pc, events = previous.oracle(code, initial, 2)
            self.assertEqual(pc, 0x14098)
            self.assertEqual(events, [])
            self.assertEqual(regs[15], 0)


if __name__ == '__main__':
    unittest.main()
