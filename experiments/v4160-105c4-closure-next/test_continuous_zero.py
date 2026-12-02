import unittest
import continuous_zero as c


class ContinuousZero(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = c.outer.image()

    def state(self, byte=0):
        r = [0] * 32
        r[1], r[2], r[8], r[10] = 0x7770, 0x4000, 0x1234, 0x5000
        m = {a: 0 for a in range(0x3fe0, 0x4000)}
        m.update({0x5000: 0x1c, 0x5001: 2, 0x5002: 99, 0x5003: byte, 0x2000bfb5: 3})
        return r, m

    def test_all_bytes(self):
        for byte in range(256):
            with self.subTest(byte=byte):
                r, m = self.state(byte)
                result = c.run(self.raw, r, m)
                steps = result['steps']
                self.assertTrue(result['outer_trace'])
                self.assertTrue(all(len(entry) == 2 and isinstance(entry[0], int) and
                                    isinstance(entry[1], tuple) for entry in result['outer_trace']))
                pcs = [s[0] for s in steps]
                self.assertEqual(pcs[pcs.index(0x10846):pcs.index(0x1084a)+1],
                                 [0x10846, 0x105c4, 0x105c8, 0x105ca, 0x105ce, 0x10848, 0x1084a])
                self.assertEqual(next(s for s in steps if s[0] == 0x105c4)[1:3], (0x10848, 0x3fe0))
                self.assertEqual(result['events'][:5], [
                    (0x10946, 'write', 0x3ff8, 4, 0x1234),
                    (0x10954, 'write', 0x3ffc, 4, 0x7770),
                    (0x10842, 'write', 0x3fe8, 4, 0x5000),
                    (0x10844, 'write', 0x3fec, 4, 0x1095a),
                    (0x105c4, 'read', 0x5003, 1, byte)])
                self.assertIs(result['memory'], m)
                if byte == 4:
                    self.assertEqual(result['pc'], 0x1084c)
                    self.assertEqual(result['registers'][1:3], [0x10848, 0x3fe0])
                    self.assertEqual(result['registers'][8], 1)
                    self.assertEqual(len(result['events']), 5)
                else:
                    self.assertEqual(pcs[-6:], [0x10866, 0x10868, 0x1086a, 0x1086c, 0x1086e, 0x1095a])
                    self.assertEqual(result['events'][5:], [(0x10868, 'read', 0x3fec, 4, 0x1095a),
                                                            (0x1086a, 'read', 0x3fe8, 4, 0x5000)])
                    self.assertEqual(result['pc'], 0x109bc)
                    self.assertEqual((result['registers'][1], result['registers'][2], result['registers'][8], result['registers'][10]),
                                     (0x1095a, 0x3ff0, 0x5000, 0))

    def test_fail_closed(self):
        for address in (0x14d2e, 0x1a6c4, 0x10944, 0x10846, 0x105c4, 0x10866, 0x1095a):
            bad = bytearray(self.raw); bad[address - 0x8000] ^= 1
            with self.subTest(address=address), self.assertRaisesRegex(ValueError, 'image identity'):
                c.run(bad, *self.state())
        windows = [(0x10944, c.composition.PREFIX), (0x1083c, c.composition.CALLER),
                   (0x105c4, c.composition.LEAF), *c.EXTRA.items(),
                   *((address, bytes.fromhex(blob)) for address, blob in c.outer.WINDOWS.items())]
        for address, blob in windows:
            for offset in range(len(blob)):
                with self.subTest(window=address, offset=offset):
                    bad = bytearray(self.raw); bad[address - 0x8000 + offset] ^= 1
                    with self.assertRaisesRegex(ValueError, 'window identity'):
                        c.composition.window(bad, address, blob)
        for address, value, error in ((0x2000bfb5, 4, 'unsupported table edge'),
                                      (0x5000, 0xa9, 'unknown PC'),
                                      (0x2000bfb5, None, 'unmapped RAM')):
            with self.subTest(address=address, value=value):
                r, m = self.state()
                if value is None: del m[address]
                else: m[address] = value
                expected = m.copy()
                expected.update({0x3ff8: 0x34, 0x3ff9: 0x12,
                                 0x3ffa: 0, 0x3ffb: 0,
                                 0x3ffc: 0x70, 0x3ffd: 0x77,
                                 0x3ffe: 0, 0x3fff: 0})
                with self.assertRaisesRegex(ValueError, error): c.run(self.raw, r, m)
                self.assertEqual(m, expected)
        r, m = self.state(); del m[0x5003]
        with self.assertRaisesRegex(ValueError, 'unmapped'): c.run(self.raw, r, m)
        r, m = self.state(); r[10] = 0x3ff8
        with self.assertRaisesRegex(ValueError, 'alias'): c.run(self.raw, r, m)
        r, m = self.state(); r[2] = 0x2000bfbc
        with self.assertRaisesRegex(ValueError, 'mode byte alias'): c.run(self.raw, r, m)
        r, m = self.state(); r[10] = 0x2000bfb4
        with self.assertRaisesRegex(ValueError, 'mode byte alias'): c.run(self.raw, r, m)
        r, m = self.state(); m[0x8000] = 0
        with self.assertRaisesRegex(ValueError, 'overlaps ROM'): c.run(self.raw, r, m)


if __name__ == '__main__':
    unittest.main()
