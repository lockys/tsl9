"""Compose two bounded projections; this is not a continuous CPU execution."""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


entry = load('queue_return_decoder', HERE.parent / 'v4160-queue-return-12d76-next' / 'decoder.py')
tail = load('queue_epilogue', HERE / 'test_epilogue.py')


def compose(image, s1, sp, memory):
    decision = entry.run(image, s1)
    if decision['pc'] != 0x12cf8:
        return decision, None
    return decision, tail.project(tail.decode(image), sp, memory)


class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = tail.image()
        cls.sp = 0x20001000
        cls.memory = {}
        for index, (_, offset) in enumerate(tail.decode(cls.data)):
            value = 0x12340001 + 2*index
            for i in range(4):
                cls.memory[cls.sp + offset + i] = (value >> (8*i)) & 255

    def test_equal_path_restores_saved_caller_s1(self):
        decision, (regs, sp, pc, events) = compose(self.data, 31, self.sp, self.memory)
        self.assertEqual(decision, {'s1':32, 'a5':32, 'pc':0x12cf8})
        self.assertEqual(regs[9], 0x12340005)
        self.assertEqual((sp, pc, len(events)), (self.sp+80, 0x12340000, 9))

    def test_unequal_path_does_not_read_stack(self):
        for s1 in (30, 0xffffffff):
            decision, restored = compose(self.data, s1, self.sp, {})
            self.assertEqual(decision['pc'], 0x12c86)
            self.assertIsNone(restored)

    def test_equal_path_requires_saved_bytes(self):
        with self.assertRaisesRegex(ValueError, 'missing stack byte'):
            compose(self.data, 31, self.sp, {})


if __name__ == '__main__':
    unittest.main(verbosity=2)
