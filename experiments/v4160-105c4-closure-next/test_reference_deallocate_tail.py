import hashlib
import unittest
from unittest.mock import patch

import reference_40068 as ref
import reference_deallocate_tail as tail


class TailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = ref.CARRIER.read_bytes()

    def fixture(self, a0=0, sp=0x1000, marker=0):
        r = dict(sp=sp, s0=0x11223344, s1=0x55667788,
                 ra=0xaabbccdd, a0=a0, a4=77, a5=88)
        m = {(sp - 16 + i) & tail.MASK: 0 for i in range(16)}
        m.update({0x4002420c + i: b for i, b in enumerate(b'\x78\x56\x34\x12')})
        if a0:
            m[(a0 - 2) & tail.MASK] = marker
        return r, m

    def check_path(self, execute, a0, marker, stop, result):
        r, m = self.fixture(a0, marker=marker)
        before = (r.copy(), m.copy())
        out, mem, events, pc = execute(self.raw, r, m)
        self.assertEqual((r, m), before)
        self.assertEqual((pc, out['a0']), (stop, result))
        expected = [('store', 0xff8, 4, 0x11223344),
                    ('store', 0xff4, 4, 0x55667788),
                    ('store', 0xffc, 4, 0xaabbccdd),
                    ('load', 0x4002420c, 4, 0x12345678),
                    ('store', 0x4002420c, 4, 0), ('fence.i',)]
        if a0:
            expected.append(('load', 0x1ffe, 1, marker))
            self.assertEqual((out['a4'], out['a5']), (marker, 255))
        else:
            self.assertEqual((out['a4'], out['a5']), (77, 88))
        if stop == 0x431e2:
            expected.extend([('store', 0x4002420c, 4, 0x12345678),
                             ('load', 0xffc, 4, 0xaabbccdd),
                             ('load', 0xff8, 4, 0x11223344),
                             ('load', 0xff4, 4, 0x55667788)])
            self.assertEqual((out['sp'], out['ra'], out['s0'], out['s1']),
                             (0x1000, 0xaabbccdd, 0x11223344, 0x55667788))
            self.assertEqual(out['ra'] & ~1, 0xaabbccdc)
            mmio = b'\x78\x56\x34\x12'
        else:
            self.assertEqual(out['ra'], 0x200001f8)
            self.assertEqual((out['ra'] - 232) & 0xfffffffe, 0x20000110)
            self.assertEqual(out['sp'], 0xff0)
            mmio = bytes(4)
        self.assertEqual(events, expected)
        self.assertEqual(bytes(mem[0x4002420c+i] for i in range(4)), mmio)

    def test_paths(self):
        for case in [(0, 0, 0x431e2, 5), (0x2000, 1, 0x431e2, 4),
                     (0x2000, 255, 0x431fc, 0x2000)]:
            with self.subTest(case=case):
                self.check_path(tail.execute, *case)

    def test_zero_restore_mutant_is_detected(self):
        # Compile an in-memory semantic mutant: only the zero-path restore writes zero.
        from pathlib import Path
        source = Path(tail.__file__).read_text(encoding='utf-8')
        original = "        elif pc in (0x431d4, 0x431f0):\n            store(r['s0'] + 0x20c, r['s1'])"
        mutant = ("        elif pc == 0x431d4:\n            store(r['s0'] + 0x20c, 0)\n"
                  "        elif pc == 0x431f0:\n            store(r['s0'] + 0x20c, r['s1'])")
        self.assertEqual(source.count(original), 1)
        namespace = {}
        exec(compile(source.replace(original, mutant), '<zero-restore-mutant>', 'exec'), namespace)
        with self.assertRaises(AssertionError):
            self.check_path(namespace['execute'], 0, 0, 0x431e2, 5)
        # The mutation is specific to zero, not a broken harness for the other paths.
        self.check_path(namespace['execute'], 0x2000, 1, 0x431e2, 4)
        self.check_path(namespace['execute'], 0x2000, 255, 0x431fc, 0x2000)

    def test_aliases_and_wrap(self):
        # Marker is a byte of saved s0, not its initial mapping.
        r, m = self.fixture(0xffa, marker=0xff)
        out, _, events, pc = tail.execute(self.raw, r, m)
        self.assertEqual(pc, 0x431e2)
        self.assertIn(('load', 0xff8, 1, 0x44), events)
        # Marker observes zeroed MMIO; restoration recovers the aliased saved ra.
        r, m = self.fixture(0x4002420e, sp=0x40024210, marker=255)
        out, _, events, pc = tail.execute(self.raw, r, m)
        self.assertEqual(pc, 0x431e2)
        self.assertIn(('load', 0x4002420c, 1, 0), events)
        self.assertEqual(out['ra'], 0xaabbccdd)
        r, m = self.fixture(1, marker=255)
        out, _, events, pc = tail.execute(self.raw, r, m)
        self.assertEqual(pc, 0x431fc)
        self.assertIn(('load', 0xffffffff, 1, 255), events)
        r, m = self.fixture(sp=4)
        out, _, _, pc = tail.execute(self.raw, r, m)
        self.assertEqual((pc, out['sp']), (0x431e2, 4))

    def test_invalid_mapping(self):
        r, m = self.fixture(0x2000)
        del m[0x1ffe]
        with self.assertRaisesRegex(ValueError, 'unmapped'):
            tail.execute(self.raw, r, m)
        r, m = self.fixture()
        m[1] = 256
        with self.assertRaisesRegex(ValueError, 'invalid memory'):
            tail.execute(self.raw, r, m)
        del r['a0']
        with self.assertRaises(ValueError):
            tail.execute(self.raw, r, m)

    def test_allowlist_even_if_inspector_is_mutated(self):
        for pc in tail.INSTRUCTIONS:
            raw = bytearray(self.raw)
            raw[pc - ref.BASE] ^= 1
            # Bypass structural inspector only to isolate the independent fetch guard.
            with patch.object(ref, 'inspect', return_value={}):
                r, m = self.fixture(0x2000 if pc >= 0x431e4 else 0,
                                    marker=255 if pc in (0x431f8, 0x431fc) else 0)
                with self.subTest(pc=hex(pc)):
                    with self.assertRaisesRegex(ValueError, 'unknown instruction'):
                        tail.execute(raw, r, m)
            self.assertNotEqual(hashlib.sha256(raw).hexdigest(), ref.DIGEST)
            with patch.object(ref, 'DIGEST', hashlib.sha256(raw).hexdigest()):
                with self.assertRaises(ValueError):
                    tail.execute(raw, *self.fixture())

    def test_snapshot_callback(self):
        raw = bytearray(self.raw)
        r, m = self.fixture(0x2000, marker=255)
        expected = tail.execute(raw, r, m)
        class MutatingRegisters(dict):
            def items(self):
                raw[0x431f8-ref.BASE] ^= 1
                return super().items()
        self.assertEqual(tail.execute(raw, MutatingRegisters(r), m), expected)
        with self.assertRaisesRegex(ValueError, 'carrier identity'):
            tail.execute(raw, r, m)


if __name__ == '__main__':
    unittest.main()
