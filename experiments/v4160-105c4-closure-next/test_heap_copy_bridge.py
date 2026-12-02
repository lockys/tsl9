import copy
import json
import unittest
import heap_copy_bridge as b


class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = b.ref.CARRIER.read_bytes()

    def test_bridge(self):
        m, n = b.bridge(self.raw)
        self.assertEqual(n, 2957)
        self.assertEqual(m.read(b.DST, 11828), b.at(self.raw, b.SRC, 11828))
        self.assertEqual(m.read(b.HEAP, 212), b.at(self.raw, 0x40380, 212))
        with self.assertRaises(ValueError):
            m.read(b.LAST + 4, 1)

    def test_missing_word_bytes(self):
        for missing in (b.SRC + 11827, b.SRC + 11828 // 2):
            m = b.Memory()
            m.map(b.SRC, b.at(self.raw, b.SRC, 11828))
            m.map(b.DST, bytes([0xa5]) * 11828)
            del m.data[missing]
            with self.assertRaisesRegex(ValueError, 'unmapped read'):
                b.copy_words(m, b.SRC, b.DST, b.LAST)
            failed = (missing - b.SRC) // 4
            self.assertEqual(m.read(b.DST, failed * 4), b.at(self.raw, b.SRC, failed * 4))
            self.assertEqual(m.read(b.DST + failed * 4, 11828 - failed * 4), bytes([0xa5]) * (11828 - failed * 4))

    def test_boundaries(self):
        m = b.Memory()
        m.map(0x100, b'abcdefgh')
        m.map(0x200, bytes(8))
        self.assertEqual(b.copy_words(m, 0x100, 0x200, 0x200), 1)
        self.assertEqual(m.read(0x200, 8), b'abcd' + bytes(4))
        self.assertEqual(b.copy_words(m, 0x100, 0x204, 0x200), 0)
        self.assertEqual(b.copy_words(m, 0x100, 0x200, 0x204), 2)
        for args in ((0x101, 0x200, 0x200), (0x100, 0x200, 0x202), (0x100, 0x200, 0x200 + 11828)):
            with self.assertRaises(ValueError):
                b.copy_words(m, *args)
        with self.assertRaises(ValueError):
            m.read(0xff, 1)
        with self.assertRaises(ValueError):
            m.write(0x207, b'xx')

    def test_structural_byte_mutations(self):
        b.ref.inspect(self.raw)
        b.inspect_structure(self.raw)
        for start, length, message in ((0x6de30, len(b.LOADER), 'loader instructions'),
                                       (b.SEED, len(b.HELPER), 'helper instructions'),
                                       (0x40068, 4, 'slot instructions'),
                                       (0x431f8, 8, 'jalr instructions')):
            for addr in range(start, start + length):
                raw = bytearray(self.raw)
                raw[addr - b.ref.BASE] ^= 1
                with self.subTest(addr=hex(addr)), self.assertRaisesRegex(ValueError, message):
                    b.inspect_structure(bytes(raw))

    def test_evidence_mutations(self):
        evidence = json.loads((b.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))
        heap = b.at(self.raw, 0x40380, 212)
        b.check_heap_evidence(evidence, heap)
        for field in ('start', 'end', 'source_start', 'source_end', 'original_sha256'):
            e = copy.deepcopy(evidence)
            item = next(x for x in e['selected_functions'] if x['name'] == 'tsl9_candidate_heap_release_20000110')
            item[field] = 'bad' if field == 'original_sha256' else item[field] + 1
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'heap evidence metadata'):
                b.check_heap_evidence(e, heap)
        for field, message in (('addr', 'address'), ('source_flash_PC', 'address'), ('size', 'size'), ('bytes', 'bytes')):
            e = copy.deepcopy(evidence)
            op = next(x for x in e['selected_functions'] if x['name'] == 'tsl9_candidate_heap_release_20000110')['operations'][1]
            op[field] = ('00' + op[field][2:]) if field == 'bytes' else op[field] + 1
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'heap evidence ' + message):
                b.check_heap_evidence(e, heap)
        e = copy.deepcopy(evidence)
        op = next(x for x in e['selected_functions'] if x['name'] == 'tsl9_candidate_heap_release_20000110')['operations'][1]
        op['bytes'] = op['bytes'][:-2]
        with self.assertRaisesRegex(ValueError, 'heap evidence size'):
            b.check_heap_evidence(e, heap)
        for action in ('delete', 'duplicate', 'truncate'):
            e = copy.deepcopy(evidence)
            ops = next(x for x in e['selected_functions'] if x['name'] == 'tsl9_candidate_heap_release_20000110')['operations']
            if action == 'delete': del ops[1]
            elif action == 'duplicate': ops.insert(1, copy.deepcopy(ops[0]))
            else: ops.pop()
            with self.subTest(action=action), self.assertRaises(ValueError):
                b.check_heap_evidence(e, heap)
        with self.assertRaisesRegex(ValueError, 'digest'):
            b.check_heap_evidence(evidence, bytes(212))

    def test_missing_destination_and_read_before_write(self):
        for missing_source in (False, True):
            m = b.Memory()
            m.map(0x100, b'abcdefghijkl')
            m.map(0x200, bytes([0xa5]) * 12)
            del m.data[0x205]
            if missing_source:
                del m.data[0x105]
            with self.assertRaisesRegex(ValueError, 'unmapped read' if missing_source else 'unmapped write'):
                b.copy_words(m, 0x100, 0x200, 0x208)
            self.assertEqual(m.read(0x200, 4), b'abcd')
            self.assertEqual([m.data.get(i) for i in range(0x204, 0x20c)], [0xa5, None, 0xa5, 0xa5, 0xa5, 0xa5, 0xa5, 0xa5])

    def test_overlap(self):
        m = b.Memory()
        m.map(0x100, b'aaaabbbbccccdddd')
        b.copy_words(m, 0x100, 0x104, 0x10c)
        self.assertEqual(m.read(0x100, 16), b'aaaaaaaaaaaaaaaa')
        m = b.Memory()
        m.map(0x100, b'aaaabbbbccccdddd')
        b.copy_words(m, 0x104, 0x100, 0x108)
        self.assertEqual(m.read(0x100, 16), b'bbbbccccdddddddd')

    def test_mutations_identity(self):
        for addr in (0x40380, 0x6de30, 0x40280, 0x431fc, 0x40068):
            raw = bytearray(self.raw)
            raw[addr - b.ref.BASE] ^= 1
            with self.subTest(addr=hex(addr)), self.assertRaisesRegex(ValueError, 'identity'):
                b.bridge(bytes(raw))
        with self.assertRaisesRegex(ValueError, 'identity'):
            b.bridge(self.raw[:-1])


if __name__ == '__main__':
    unittest.main()
