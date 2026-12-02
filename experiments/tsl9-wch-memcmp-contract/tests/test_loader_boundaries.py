"""Independent bounded image-loader backend; conditional host model, not ISA/hardware."""
import ctypes as c
import hashlib
import tempfile
import unittest

from test_branch_replay import APP, CASE, CARRIERS, Request, build_library, validate

CALLBACK = c.CFUNCTYPE(c.c_int, c.c_void_p, c.POINTER(Request), c.POINTER(c.c_uint32))


class Backend(c.Structure):
    _fields_ = [('context', c.c_void_p), ('invoke', CALLBACK)]


class Model(c.Structure):
    _fields_ = [('backend', Backend), ('last', Request)] + [
        (name, c.c_uint32) for name in ('operations', 'max_operations', 'saved_mmio',
                                        'return_value', 'boundary_pc', 'saved_known',
                                        'restored', 'return_known', 'xwchc_profile', 'flow')]


class LoaderBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = APP.read_bytes()
        cls.carriers = [(CASE / entry[1]).read_bytes() for entry in CARRIERS]
        validate(cls.app, cls.carriers)
        if len(cls.app) != 76800 or hashlib.sha256(cls.app).hexdigest() != '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
            raise ValueError('full original app identity changed')
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.lib = build_library(cls.tmp.name)
        cls.lib.loader_init.argtypes = [c.POINTER(Model), c.POINTER(Backend), c.c_uint]
        cls.lib.loader_compare.argtypes = [c.POINTER(Model), c.c_uint32, c.c_uint32, c.c_uint32]
        cls.lib.loader_compare.restype = c.c_int

    @classmethod
    def tearDownClass(cls):
        import os
        if os.name == 'nt':
            import _ctypes
            _ctypes.FreeLibrary(cls.lib._handle)
        cls.tmp.cleanup()

    def run_model(self, carrier, marker, length, left_limit=21, right_limit=21):
        # Only explicitly mapped bytes are readable, using original virtual addresses.
        regions = [(marker, carrier[marker - 0x40000:marker - 0x40000 + left_limit]),
                   (0x1ab1c, self.app[0x1ab1c - 0x8000:0x1ab1c - 0x8000 + right_limit])]
        events, mmio = [], [0xfedcba98]

        @CALLBACK
        def invoke(_, req, out):
            r = req.contents
            events.append((r.kind, r.pc, r.address, r.value))
            if r.kind == 0 and r.address == 0x4002420c:
                out[0] = mmio[0]
            elif r.kind == 1 and r.address == 0x4002420c:
                mmio[0] = r.value
            elif r.kind == 2:
                pass
            elif r.kind == 3:
                for base, data in regions:
                    if base <= r.address < base + len(data):
                        out[0] = data[r.address - base]
                        break
                else:
                    return 0
            else:
                return 0
            return 1

        backend = Backend(None, invoke)
        model = Model()
        self.lib.loader_init(c.byref(model), c.byref(backend), 1)
        flow = self.lib.loader_compare(c.byref(model), marker, 0x1ab1c, length)
        return flow, model, events, mmio[0]

    def test_zero_length_does_not_read_image_but_restores_mmio(self):
        for entry, carrier in zip(CARRIERS, self.carriers):
            with self.subTest(carrier=entry[0]):
                flow, m, events, mmio = self.run_model(carrier, entry[5], 0, 0, 0)
                self.assertEqual((flow, m.return_known, m.return_value, m.restored, mmio), (0, 1, 1, 1, 0xfedcba98))
                self.assertEqual([e[0] for e in events], [0, 1, 2, 1])
                self.assertEqual(events[-1][1], 0x2000045e)

    def test_partial_reads_stop_without_inventing_return_or_restore(self):
        for entry, carrier in zip(CARRIERS, self.carriers):
            for left, right, expected_pc in [(3, 21, 0x20000474), (21, 3, 0x20000478)]:
                with self.subTest(carrier=entry[0], left=left, right=right):
                    flow, m, events, mmio = self.run_model(carrier, entry[5], 21, left, right)
                    self.assertEqual((flow, m.return_known, m.restored, mmio), (1, 0, 0, 0))
                    self.assertEqual(events[-1][1:3], (expected_pc, (entry[5] if left == 3 else 0x1ab1c) + 3))
                    self.assertEqual(len(events), 3 + 2 * 3 + (1 if left == 3 else 2))
                    self.assertFalse(any(e[0] == 1 for e in events[2:]))

    def test_mismatch_precedes_unmapped_tail(self):
        entry, carrier = CARRIERS[1], self.carriers[1]
        flow, m, events, mmio = self.run_model(carrier, entry[5], 22, 21, 21)
        self.assertEqual((flow, m.return_known, m.return_value, m.restored, mmio), (0, 1, 0, 1, 0xfedcba98))
        self.assertEqual(events[-1][1], 0x20000482)
        self.assertEqual(len(events), 46)
        # Under this model the original caller tests full a0: zero -> local loop.
        self.assertEqual(0x19a0a if m.return_value else 0x19a08, 0x19a08)

    def test_reject_truncated_original_and_carrier(self):
        with self.assertRaises(ValueError):
            validate(self.app[:0x100], self.carriers)
        with self.assertRaises(ValueError):
            validate(self.app, [self.carriers[0][:-1], self.carriers[1]])


if __name__ == '__main__':
    unittest.main()
