"""Deterministic synthetic-map checks, not a device fault oracle."""
import runpy
import unittest

fault_model = runpy.run_path('scripts/rf_tx_copy_fault_prefix.py')
reference = runpy.run_path('scripts/rf_tx_copy_model.py')
copy_prefix = fault_model['copy_prefix']
tx_copy = reference['tx_copy']
word_copy = reference['tx_copy_from_word']
W = reference['POINTER_WORD']
END = 1 << 32


def oracle(memory, p, source, length, kind):
    # Independent event schedule: the data for each store is captured only
    # after its preceding load, so overlapping ranges remain live.
    state = memory.copy()
    stores = []
    register = None
    operations = [('store', p, kind & 255, 0),
                  ('store', p + 1, length & 255, 0)]
    for i in range(length):
        operations.extend([('load', source + i, None, i),
                           ('store', p + 2 + i, None, i)])
    for op, address, literal, offset in operations:
        if address not in state:
            return state, tuple(stores), (op, address), offset, register
        if op == 'load':
            register = state[address]
        else:
            value = register if literal is None else literal
            state[address] = value
            stores.append((address, value))
    return state, tuple(stores), None, length, register


class SyntheticOracleTests(unittest.TestCase):
    def check_case(self, memory, p, source, length, kind=0x123):
        saved = memory.copy()
        r = copy_prefix(memory, p, source, length, kind)
        actual = (r.memory, r.stores, r.fault, r.offset, r.byte_register)
        self.assertEqual(actual, oracle(saved, p, source, length, kind))
        self.assertEqual(memory, saved)
        if r.fault is None:
            self.assertEqual(r.memory, tx_copy(saved, p, source, length, kind))
        return r

    def test_each_header_missing(self):
        for missing in (100, 101):
            with self.subTest(missing=missing):
                m = {a: a & 255 for a in list(range(100, 108)) + list(range(200, 206))}
                del m[missing]
                self.check_case(m, 100, 200, 6)

    def test_each_source_missing(self):
        for missing in range(200, 206):
            with self.subTest(missing=missing):
                m = {a: a & 255 for a in list(range(100, 108)) + list(range(200, 206))}
                del m[missing]
                r = self.check_case(m, 100, 200, 6)
                self.assertEqual(r.fault, ('load', missing))

    def test_each_destination_missing(self):
        for missing in range(102, 108):
            with self.subTest(missing=missing):
                m = {a: a & 255 for a in list(range(100, 108)) + list(range(200, 206))}
                del m[missing]
                r = self.check_case(m, 100, 200, 6)
                self.assertEqual(r.fault, ('store', missing))

    def test_overlap_every_missing_byte(self):
        for source in range(96, 109):
            for missing in range(96, 115):
                with self.subTest(source=source, missing=missing):
                    m = {a: (a * 19) & 255 for a in range(96, 115) if a != missing}
                    self.check_case(m, 100, source, 6)

    def test_overlap_all_present(self):
        for source in range(95, 112):
            with self.subTest(source=source):
                self.check_case({a: a & 255 for a in range(90, 125)}, 100, source, 8)

    def test_zero_length(self):
        r = self.check_case({100: 1, 101: 2}, 100, 200, 0)
        self.assertEqual((r.offset, r.byte_register), (0, None))

    def test_header_alias_source(self):
        r = self.check_case({a: a for a in range(10, 16)}, 10, 10, 4, 77)
        self.assertEqual(r.memory[12], 77)
        self.assertEqual(r.memory[13], 4)

    def test_forward_propagation(self):
        r = self.check_case({a: a for a in range(10, 17)}, 10, 12, 5)
        self.assertEqual([r.memory[a] for a in range(12, 17)], list(range(12, 17)))

    def test_shifted_forward_propagation(self):
        r = self.check_case({a: a for a in range(10, 18)}, 10, 11, 6)
        self.assertEqual([r.memory[a] for a in range(11, 18)], [6] * 7)

    def test_pointer_alias_reload_after_completion(self):
        for p in range(W - 4, W + 4):
            with self.subTest(p=p):
                m = {a: 0 for a in range(W - 8, W + 16)}
                m.update({200 + i: i + 1 for i in range(8)})
                m.update({W + i: b for i, b in enumerate(p.to_bytes(4, 'little'))})
                r = self.check_case(m, p, 200, 8)
                final, loaded, reloaded = word_copy(m, 200, 8, 0x123)
                self.assertEqual((final, loaded, reloaded),
                                 (r.memory, p, int.from_bytes(bytes(r.memory[W+i] for i in range(4)), 'little')))

    def test_pointer_alias_fault_does_not_imply_reload(self):
        p = W
        m = {W+i: b for i, b in enumerate(p.to_bytes(4, 'little'))}
        m.update({200: 42, 201: 43, 202: 44})
        r = self.check_case(m, p, 200, 3)
        self.assertEqual(r.fault, ('store', W + 4))
        self.assertEqual(r.stores[:2], ((W, 0x23), (W + 1, 3)))

    def test_upper_bound_legal(self):
        self.check_case({END-3: 1, END-2: 2, END-1: 3, 1: 9}, END-3, 1, 1)
        self.check_case({1: 1, 2: 2, 3: 3, END-1: 4}, 1, END-1, 1)

    def test_wrapping_and_invalid_are_preflight_errors(self):
        for p, source, length in ((END-2, 1, 0), (END-3, 1, 2), (1, END-1, 2), (1, 0, 0)):
            with self.subTest(p=p, source=source, length=length):
                with self.assertRaises(ValueError):
                    copy_prefix({}, p, source, length, 1)
        with self.assertRaises(ValueError):
            copy_prefix({55: 256}, 1, 2, 0, 1)

    def test_load_fault_keeps_previous_register(self):
        r = self.check_case({10: 0, 11: 0, 12: 0, 13: 0, 20: 55}, 10, 20, 2)
        self.assertEqual((r.fault, r.offset, r.byte_register), (('load', 21), 1, 55))

    def test_store_fault_keeps_current_register(self):
        r = self.check_case({10: 0, 11: 0, 12: 0, 20: 55, 21: 66}, 10, 20, 2)
        self.assertEqual((r.fault, r.offset, r.byte_register), (('store', 13), 1, 66))


if __name__ == '__main__':
    unittest.main()
