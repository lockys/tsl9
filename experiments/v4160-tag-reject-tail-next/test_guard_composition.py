"""Composition of two bounded handwritten slices, not continuous CPU execution."""
import importlib.util
from pathlib import Path
import unittest
import model as tail

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / 'experiments/v4160-tag-16b7c-entry-next/test.py'
spec = importlib.util.spec_from_file_location('tag_entry_model', path)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class Composition(unittest.TestCase):
    def test_all_tag_values_through_reject_tail(self):
        image = tail.IMAGE.read_bytes(); code = tail.load_window(image)
        rows = guard.decode(image[guard.START-0x8000:0x16b8c-0x8000])
        self.assertEqual(rows, guard.EXPECTED)
        counts = {0x16b8c: 0, 0x16c6c: 0}
        for tag in range(256):
            initial = [0]*32
            initial[1] = 0x12345679; initial[10] = 0xfffffff8
            memory = {3: tag}
            state, pc, events = guard.oracle(rows, initial, memory)
            counts[pc] += 1
            self.assertEqual(events, [(3, 1, tag)])
            if pc == 0x16c6c:
                state, target = tail.run(code, state)
                expected = initial[:]; expected[10] = expected[15] = 4; expected[14] = 1
                self.assertEqual((state, target, memory), (expected, 0x12345678, {3: tag}))
            else:
                self.assertIn(tag, (1, 2))
                self.assertEqual((state[14], state[15]), (1, tag - 1))
        self.assertEqual(counts, {0x16b8c: 2, 0x16c6c: 254})


if __name__ == '__main__': unittest.main()
