"""Deterministic synthetic properties; not a hardware or ROM test."""
import runpy
import unittest
from collections import UserDict

m = runpy.run_path('scripts/rf_tx_copy_model.py')
copy = m['tx_copy']
from_word = m['tx_copy_from_word']
W = m['POINTER_WORD']
END = 1 << 32


def oracle(memory, p, source, length, packet_type):
    # Explicit byte-at-a-time execution, independent of range validation.
    result = memory.copy()
    result[p] = packet_type & 255
    result[p + 1] = length & 255
    for offset in range(length):
        byte = result[source + offset]
        result[p + 2 + offset] = byte
    return result


class TracedMap(UserDict):
    def __init__(self, data):
        super().__init__(data)
        self.reads = []

    def __getitem__(self, key):
        self.reads.append(key)
        return super().__getitem__(key)


class CopyProperties(unittest.TestCase):
    def test_all_small_overlaps_and_pointer_aliases(self):
        for p in range(W - 6, W + 5):
            for source in range(W - 8, W + 9):
                for length in range(7):
                    before = {a: (a * 73 + 19) & 255 for a in range(W - 10, W + 24)}
                    for i, b in enumerate(p.to_bytes(4, 'little')):
                        before[W + i] = b
                    saved = before.copy()
                    expected = oracle(before, p, source, length, 0x1234a5)
                    with self.subTest(p=p-W, source=source-W, length=length):
                        after, initial, reload = from_word(before, source, length, 0x1234a5)
                        self.assertEqual(after, expected)
                        self.assertEqual(initial, p)
                        self.assertEqual(reload, int.from_bytes(bytes(expected[W+i] for i in range(4)), 'little'))
                        self.assertEqual(before, saved)

    def test_u32_edges_and_zero_length(self):
        cases = [(END-3, 1, 1), (END-3, END-1, 1), (0, END-1, 1),
                 (END-3, END-1, 0)]
        for p, source, length in cases:
            before = {a: (a ^ 0x35) & 255 for a in set(range(p, p+2+length)) | set(range(source, source+length))}
            with self.subTest(p=p, source=source, length=length):
                self.assertEqual(copy(before, p, source, length, 0x100), oracle(before, p, source, length, 0x100))
        for p, source, length in [(END-2, 1, 0), (END-3, 1, 2), (0, END-1, 2), (0, 0, 0)]:
            with self.subTest(p=p, source=source, length=length), self.assertRaises(ValueError):
                copy({}, p, source, length, 0)

    def test_unmapped_invalid_and_no_caller_mutation(self):
        base = {10: 1, 11: 2, 12: 3, 20: 4}
        for address in base:
            for invalid in ('missing', -1, 256, True, None):
                memory = base.copy()
                if invalid == 'missing':
                    del memory[address]
                else:
                    memory[address] = invalid
                saved = memory.copy()
                with self.subTest(address=address, invalid=invalid), self.assertRaises(ValueError):
                    copy(memory, 10, 20, 1, 3)
                self.assertEqual(memory, saved)
        for missing in range(4):
            memory = {W+i: 0 for i in range(4) if i != missing}
            with self.subTest(missing=missing), self.assertRaises(ValueError):
                from_word(memory, 1, 0, 0)

    def test_snapshot_reads_unrelated_bytes_not_live_access_trace(self):
        memory = TracedMap({10: 1, 11: 2, 12: 3, 20: 4, 99: 5})
        after = copy(memory, 10, 20, 1, 7)
        self.assertIn(99, memory.reads)  # dict(memory) snapshots the entire mapping
        self.assertEqual(after[12], 4)
        self.assertEqual(memory.data, {10: 1, 11: 2, 12: 3, 20: 4, 99: 5})


if __name__ == '__main__':
    unittest.main()
