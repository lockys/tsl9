import unittest
import caller_direct_edges as e


def encode(d, mapping, base):
    value = base
    for source, dest in mapping:
        value |= ((d >> source) & 1) << dest
    return value


B = [(12, 31), (11, 7)] + [(i, i + 7) for i in range(1, 5)] + [(i, i + 20) for i in range(5, 11)]
J = [(20, 31), (11, 20)] + [(i, i) for i in range(12, 20)] + [(i, i + 20) for i in range(1, 11)]
CJ = list(zip((11, 4, 9, 8, 10, 6, 7, 3, 2, 1, 5), range(12, 1, -1)))
CB = [(8, 12), (4, 11), (3, 10), (7, 6), (6, 5), (2, 4), (1, 3), (5, 2)]


class DirectEdgesTest(unittest.TestCase):
    def test_displacements(self):
        for decoder, mapping, base, bits, kind in (
            (e.decode32, B, 0x63, 13, 'b-type'),
            (e.decode32, J, 0x6f, 21, 'jal'),
            (e.decode16, CJ, 0xa001, 12, 'c.j'),
            (e.decode16, CJ, 0x2001, 12, 'c.jal'),
            (e.decode16, CB, 0xc001, 9, 'c.beqz'),
            (e.decode16, CB, 0xe001, 9, 'c.bnez')):
            for d in (-(1 << (bits - 1)), -2, 0, 2, (1 << (bits - 1)) - 2):
                with self.subTest(kind=kind, d=d):
                    self.assertEqual(decoder(encode(d, mapping, base)), (kind, d))
        for funct in (2, 3):
            self.assertIsNone(e.decode32(0x63 | funct << 12))
        self.assertIsNone(e.decode16(0xa000))

    def test_known_single_bit_encodings(self):
        # Literal instruction words from the RISC-V immediate layouts, not encode().
        vectors = (
            (e.decode32, 'b-type', (
                (0x00000163, 2), (0x00000263, 4), (0x00000463, 8),
                (0x00000863, 16), (0x02000063, 32), (0x04000063, 64),
                (0x08000063, 128), (0x10000063, 256), (0x20000063, 512),
                (0x40000063, 1024), (0x000000e3, 2048), (0x80000063, -4096))),
            (e.decode32, 'jal', (
                (0x0020006f, 2), (0x0040006f, 4), (0x0080006f, 8),
                (0x0100006f, 16), (0x0200006f, 32), (0x0400006f, 64),
                (0x0800006f, 128), (0x1000006f, 256), (0x2000006f, 512),
                (0x4000006f, 1024), (0x0010006f, 2048), (0x0000106f, 4096),
                (0x0000206f, 8192), (0x0000406f, 16384), (0x0000806f, 32768),
                (0x0001006f, 65536), (0x0002006f, 131072),
                (0x0004006f, 262144), (0x0008006f, 524288), (0x8000006f, -1048576))),
            (e.decode16, 'c.j', (
                (0xa009, 2), (0xa011, 4), (0xa021, 8), (0xa801, 16),
                (0xa005, 32), (0xa081, 64), (0xa041, 128), (0xa201, 256),
                (0xa401, 512), (0xa101, 1024), (0xb001, -2048))),
            (e.decode16, 'c.beqz', (
                (0xc009, 2), (0xc011, 4), (0xc401, 8), (0xc801, 16),
                (0xc005, 32), (0xc021, 64), (0xc041, 128), (0xd001, -256))),
        )
        for decoder, kind, cases in vectors:
            for word, displacement in cases:
                with self.subTest(kind=kind, word=hex(word)):
                    self.assertEqual(decoder(word), (kind, displacement))
                    if kind == 'c.j':
                        self.assertEqual(decoder(word ^ 0x8000), ('c.jal', displacement))
                    elif kind == 'c.beqz':
                        self.assertEqual(decoder(word ^ 0x2000), ('c.bnez', displacement))

    def test_rv32_wrap_and_range(self):
        # c.j +2 at the last halfword wraps forward; c.j -2 at zero wraps back.
        self.assertEqual(e.scan(bytes.fromhex('09a0'), 0xfffffffe, {0}),
                         [(0xfffffffe, '09a0', 'c.j', 2, 0)])
        self.assertEqual(e.scan(bytes.fromhex('fdbf'), 0, {0xfffffffe}),
                         [(0, 'fdbf', 'c.j', -2, 0xfffffffe)])
        for raw, base in ((b'', -2), (b'', 0x100000000), (b'', 1),
                          (b'\0\0\0', 0xfffffffe)):
            with self.subTest(base=base, length=len(raw)), self.assertRaises(ValueError):
                e.scan(raw, base, set())
        for target in (-1, 0x100000000):
            with self.subTest(target=target), self.assertRaises(ValueError):
                e.scan(b'', 0, {target})
        self.assertEqual(e.scan(b'\0\0', 0xfffffffe, set()), [])

    def test_end_and_overlaps(self):
        # 32-bit JAL at offset 0 and compressed jump at offset 2 overlap.
        raw = bytes.fromhex('6f0001a0')
        jal = e.decode32(int.from_bytes(raw, 'little'))
        compressed = e.decode16(int.from_bytes(raw[2:], 'little'))
        hits = e.scan(raw, 0x1000, {(0x1000 + jal[1]) & 0xffffffff,
                                      (0x1002 + compressed[1]) & 0xffffffff})
        self.assertEqual([h[0] for h in hits], [0x1000, 0x1002])
        self.assertEqual(e.scan(bytes.fromhex('6f00'), 0, {0}), [])
        self.assertEqual(len(e.scan(bytes.fromhex('000001a0'), 0, {2})), 1)
        self.assertEqual(e.scan(bytes.fromhex('01'), 0, {0}), [])
        with self.assertRaises(ValueError):
            e.scan(b'', 1, set())

    def test_original_and_mutations(self):
        raw = e.BIN.read_bytes()
        self.assertEqual(e.checked_scan(raw), [(0x17fda, '6362f702', 'b-type', 0x24, 0x17ffe)])
        for offset in (0, 0x17fda - e.BASE, len(raw) - 1):
            mutant = bytearray(raw)
            mutant[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                e.checked_scan(bytes(mutant))
        with self.assertRaises(ValueError):
            e.checked_scan(raw[:-1])
        with self.assertRaises(ValueError):
            e.checked_scan(bytes(len(raw)))


if __name__ == '__main__':
    unittest.main()
