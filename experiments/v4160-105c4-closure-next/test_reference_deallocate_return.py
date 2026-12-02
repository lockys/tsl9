import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import reference_40068 as ref
import reference_deallocate_return as model
import test_reference_deallocate_tail as fixtures


class ReturnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = ref.CARRIER.read_bytes()

    def fixture(self):
        return fixtures.TailTests().fixture(0x2000, marker=255)

    def run_model(self, helper, raw=None):
        r, m = self.fixture()
        before = r.copy(), m.copy()
        result = model.execute(self.raw if raw is None else raw, r, m, helper)
        self.assertEqual((r, m), before)
        return result

    def test_clean_and_no_return(self):
        def helper(r, m, events, target):
            self.assertEqual((target, r['ra']), (0x20000110, 0x43200))
            r['a0'], r['ra'] = 99, 0x123
            events.append(('helper',))
            return True
        r, m, e, pc = self.run_model(helper)
        self.assertEqual((pc, r['a0'], r['ra'], r['sp']), (0x431e2, 0, 0xaabbccdd, 0x1000))
        self.assertEqual(e[-5:], [('helper',), ('store', 0x4002420c, 4, 0x12345678),
                                  ('load', 0xffc, 4, 0xaabbccdd), ('load', 0xff8, 4, 0x11223344),
                                  ('load', 0xff4, 4, 0x55667788)])
        r, m, e, pc = self.run_model(lambda r, m, e, t: False)
        self.assertEqual((pc, r['ra'], r['a0']), (0x20000110, 0x43200, 0x2000))
        with self.assertRaisesRegex(ValueError, 'explicitly'):
            self.run_model(lambda *args: None)

    def test_live_alias_and_wrap(self):
        def helper(r, m, e, target):
            r.update(sp=0xfffffff8, s0=0xfffffdf8, s1=0xdeadbeef, a0=7, ra=9)
            for i in range(16):
                m[(0xfffffff8 + i) & model.MASK] = i
            return True
        r, m, e, pc = self.run_model(helper)
        # s0+20c wraps to 4, exactly the live stack's saved ra slot.
        self.assertEqual(e[-4:], [('store', 4, 4, 0xdeadbeef), ('load', 4, 4, 0xdeadbeef),
                                  ('load', 0, 4, 0x0b0a0908), ('load', 0xfffffffc, 4, 0x07060504)])
        self.assertEqual((pc, r['sp'], r['ra'], r['s0'], r['s1'], r['a0']),
                         (0x431e2, 8, 0xdeadbeef, 0x0b0a0908, 0x07060504, 0))

    def test_missing_and_invalid_helper_state(self):
        # Remove one byte only after the prefix has used the original mappings.
        for address in (0x4002420c, 0xffc, 0xff8, 0xff4):
            def missing(r, m, e, t):
                del m[address]
                return True
            with self.subTest(address=hex(address)):
                with self.assertRaisesRegex(ValueError, 'unmapped'):
                    self.run_model(missing)
        def invalid(r, m, e, t):
            m[0] = 256
            return False
        with self.assertRaisesRegex(ValueError, 'invalid memory'):
            self.run_model(invalid)

    def test_callback_exception_preserves_inputs(self):
        class HelperFailure(Exception):
            pass
        failure = HelperFailure('synthetic failure')
        r, m = self.fixture()
        before = r.copy(), m.copy()
        def helper(regs, ram, events, target):
            regs['sp'] = 0
            ram.clear()
            events.append(('helper',))
            raise failure
        with self.assertRaises(HelperFailure) as caught:
            model.execute(self.raw, r, m, helper)
        self.assertIs(caught.exception, failure)
        self.assertEqual((r, m), before)

    def test_zero_before_store(self):
        # Observe the architectural register at the store instruction itself;
        # final a0 alone cannot distinguish swapping these independent steps.
        observed = []
        def trace(frame, event, arg):
            if (event == 'call' and frame.f_code.co_name == 'store' and
                    frame.f_code.co_filename == model.__file__):
                observed.append(frame.f_back.f_locals['r']['a0'])
            return trace
        previous = sys.gettrace()
        try:
            sys.settrace(trace)
            self.run_model(lambda *args: True)
        finally:
            sys.settrace(previous)
        self.assertEqual(observed, [0])

    def test_semantic_mutants_are_killed_by_same_assertions(self):
        source = Path(model.__file__).read_text(encoding='utf-8')
        zero_store = ("        if pc == 0x43200:\n            r['a0'] = 0\n"
                      "            pc = 0x43202\n        elif pc == 0x43202:\n"
                      "            store(r['s0'] + 0x20c, r['s1'])\n            pc = 0x43206")
        swapped = ("        if pc == 0x43200:\n            pc = 0x43202\n"
                   "        elif pc == 0x43202:\n            store(r['s0'] + 0x20c, r['s1'])\n"
                   "            r['a0'] = 0\n            pc = 0x43206")
        mutants = [
            ("r['ra'] = (pc + 4) & MASK", "r['ra'] = (pc + 2) & MASK", self.test_clean_and_no_return),
            (zero_store, swapped, self.test_zero_before_store),
            ("r['ra'] = load(r['sp'] + 12)", "r['ra'] = load(r['sp'] + 8)", self.test_live_alias_and_wrap),
            ("store(r['s0'] + 0x20c, r['s1'])", "store(0x4002420c, 0x12345678)", self.test_live_alias_and_wrap),
        ]
        for old, new, test in mutants:
            with self.subTest(mutation=old):
                self.assertEqual(source.count(old), 1)
                namespace = {'__file__': model.__file__}
                exec(compile(source.replace(old, new), model.__file__, 'exec'), namespace)
                # Establish the same test passes unchanged on production first.
                test()
                with patch.object(model, 'execute', namespace['execute']):
                    with self.assertRaises(AssertionError):
                        test()

    def test_mutations_and_snapshot(self):
        for pc in model.INSTRUCTIONS:
            raw = bytearray(self.raw)
            raw[pc-ref.BASE] ^= 1
            with self.subTest(pc=hex(pc)):
                with self.assertRaises(ValueError):
                    self.run_model(lambda *x: True, raw)
                with patch.object(ref, 'DIGEST', hashlib.sha256(raw).hexdigest()):
                    with self.assertRaises(ValueError):
                        self.run_model(lambda *x: True, raw)
                with patch.object(ref, 'inspect', return_value={}):
                    with self.assertRaisesRegex(ValueError, 'unknown instruction'):
                        self.run_model(lambda *x: True, raw)
        raw = bytearray(self.raw)
        def mutate(r, m, e, t):
            raw[0x43200-ref.BASE] ^= 1
            return True
        self.assertEqual(self.run_model(mutate, raw)[3], 0x431e2)
        with self.assertRaisesRegex(ValueError, 'identity'):
            self.run_model(lambda *x: True, raw)

    def test_non_call_path_does_not_invoke_helper(self):
        r, m = fixtures.TailTests().fixture()
        def forbidden(*args):
            self.fail('helper called')
        self.assertEqual(model.execute(self.raw, r, m, forbidden)[3], 0x431e2)


if __name__ == '__main__':
    unittest.main()
