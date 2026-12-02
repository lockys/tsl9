import ctypes as C
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import model

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / 'experiments/v4160-record-dispatch-entry-next'
sys.path.insert(0, str(TESTS))
import test as entry_test
import test_81aa as getter_test
import test_next_12a14 as next_test
import test_return_restore_next as restore_test


class Tests(unittest.TestCase):
    CPP = False

    @classmethod
    def setUpClass(cls):
        cls.image = model.base.response.BIN.read_bytes()
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.entry = entry_test.compile_dll(cls.tmp.name, cls.CPP)
        cls.getter = getter_test.build(cls.tmp.name, cls.CPP)
        cls.next = next_test.build(cls.tmp.name, cls.CPP)
        cls.restore = restore_test.build_restore(cls.tmp.name, cls.CPP)
        cls.restore_bad = restore_test.build_restore(cls.tmp.name, cls.CPP, mutant=True)

    @classmethod
    def tearDownClass(cls):
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]
        for lib in (cls.entry, cls.getter, cls.next, cls.restore, cls.restore_bad):
            if not kernel.FreeLibrary(lib._handle):
                raise OSError('FreeLibrary failed')
        cls.tmp.cleanup()

    def setUp(self):
        self.regs = dict(sp=0x1000, s0=0x11111111, s3=0x2000, gp=0x4000,
                         a0=1, a1=2, a2=3, a4=4, a5=5, ra=6)
        self.mem = {0x100e: 85, 0x204c: 0x35, 0x204d: 0x12, 0x204e: 0, 0x204f: 0}

    def run_case(self, mem, provider=lambda *_: None, regs=None, nxt=True):
        return model.compose(self.image, regs or self.regs, mem, provider,
                             self.entry.entry, self.getter.getter_81aa,
                             self.next.next_12a14 if nxt else None)

    def test_branches_and_order(self):
        for byte, half, pc in ((3, None, 0x821e), (0, 1, 0x821e), (0, 2, 0x12a5e)):
            with self.subTest(byte=byte, half=half):
                mem = dict(self.mem, **{})
                mem[0x40a7] = byte
                if half is not None:
                    mem[0x1014], mem[0x1015] = half, 0
                original = mem.copy()
                out = self.run_case(mem)
                self.assertEqual(out['getter']['pc'], 0x12a14)
                self.assertEqual(out['getter']['registers']['a0'], byte)
                self.assertEqual(out['next']['pc'], pc)
                events = [('store', 0xff8, 4, 0x11111111), ('store', 0xffc, 4, 0x12d76), ('load', 0x40a7, 1, byte)]
                if half is not None:
                    events.append(('read16', 0x1014, half))
                    self.assertEqual(out['next']['registers']['a4'], half)
                    self.assertEqual(out['next']['registers']['a5'], 1)
                self.assertEqual(out['next']['events'], events)
                self.assertEqual(out['next']['registers']['ra'], 0x12a26 if pc == 0x821e else 0x12a14)
                self.assertIs(out['response']['memory'], out['next']['memory'])
                self.assertNotIn(0xff8, out['entry']['pre_entry_memory'])
                self.assertEqual(mem, original)

    def test_provider_gp_alias_and_wrap(self):
        for sp in (0x3000, 4):
            def provider(r, mem):
                r.update(sp=sp, s0=0xaabbccdd, gp=((sp-8)-167) & 0xffffffff)
                mem[(sp-8) & 0xffffffff] = 42
            out = self.run_case(self.mem, provider, nxt=False)
            address = (sp-8) & 0xffffffff
            self.assertEqual(out['entry']['pre_entry_memory'][address], 42)
            self.assertEqual(out['getter']['events'][-1], ('load', address, 1, 0xdd))
            self.assertEqual(out['getter']['registers']['gp'], (address-167) & 0xffffffff)
            self.assertEqual(out['getter']['registers']['a0'], 0xdd)
            self.assertNotIn(address, self.mem)

    def test_provider_sets_wrapping_gp_and_memory(self):
        def provider(r, mem):
            r['gp'] = 0xffffff80
            mem[0x27] = 0x6a
        out = self.run_case(self.mem, provider, nxt=False)
        self.assertEqual(out['getter']['events'][-1], ('load', 0x27, 1, 0x6a))
        self.assertEqual(out['getter']['registers']['a0'], 0x6a)
        self.assertNotIn(0x27, self.mem)

    def test_reject_missing_and_pin(self):
        mem = dict(self.mem); mem[0x100e] = 84
        out = self.run_case(mem, lambda *_: self.fail('provider called'))
        self.assertIsNone(out['entry']); self.assertIsNone(out['getter']); self.assertIsNone(out['next'])
        with self.assertRaisesRegex(ValueError, 'unmapped memory read'):
            self.run_case(self.mem)
        mem = dict(self.mem); mem[0x40a7] = 0; mem[0x1014] = 1
        with self.assertRaisesRegex(ValueError, 'unmapped memory read'):
            self.run_case(mem)
        regs = dict(self.regs); del regs['gp']
        with self.assertRaisesRegex(ValueError, 'missing register gp'):
            self.run_case(self.mem, regs=regs)
        bad = bytearray(self.image); bad[0] ^= 1
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            model.compose(bad, self.regs, self.mem, lambda *_: None, self.entry.entry, self.getter.getter_81aa)

    def test_callback_read_errors_propagate(self):
        for address, nxt in ((0x40a7, False), (0x1014, True), (0x1015, True)):
            with self.subTest(address=address):
                original_compose = model.base.compose
                def compose_with_bad_value(*args):
                    out = original_compose(*args)
                    mem = out['entry']['memory']
                    mem.update({0x40a7: 0, 0x1014: 1, 0x1015: 0})
                    mem[address] = 'bad value'
                    return out
                with mock.patch.object(model.base, 'compose', side_effect=compose_with_bad_value):
                    with self.assertRaises(TypeError):
                        self.run_case(self.mem, nxt=nxt)

    def test_direct_restore_after_rejected_halfword(self):
        for sp in (0x3000, 4):
            mem = dict(self.mem)
            mem[0x40a7] = 0
            mem[(sp+20)&0xffffffff] = 2
            mem[(sp+21)&0xffffffff] = 0
            def provider(r, _mem):
                r.update(sp=sp, s0=0xaabbccdd)
            out = self.run_case(mem, provider)
            self.assertEqual(out['next']['pc'], 0x12a5e)
            regs = out['next']['registers']
            reads, missing = [], []
            shared = out['next']['memory']
            @restore_test.first.MEM
            def read_word(_ctx, addr, width, write, value):
                for i in range(4):
                    if ((addr+i)&0xffffffff) not in shared:
                        missing.append((addr+i)&0xffffffff)
                v = sum(shared.get((addr+i)&0xffffffff, 0) << (8*i) for i in range(4))
                reads.append((addr, width, write, v))
                return v
            state = restore_test.first.State(*(regs[n] for n in ('sp','s0','ra','a0','a1','a2','a5')), 0x12a5e)
            self.restore.restore_12a5e_next(C.byref(state), read_word, None)
            self.assertEqual(missing, [])
            self.assertEqual(reads, [((sp-4)&0xffffffff, 4, 0, 0x12d76),
                                     ((sp-8)&0xffffffff, 4, 0, 0xaabbccdd)])
            self.assertEqual((state.sp, state.s0, state.ra, state.pc),
                             (sp, 0xaabbccdd, 0x12d76, 0x12d76))
            reads.clear()
            bad = restore_test.first.State(*(regs[n] for n in ('sp','s0','ra','a0','a1','a2','a5')), 0x12a5e)
            self.restore_bad.restore_12a5e_next(C.byref(bad), read_word, None)
            self.assertEqual(reads, [((sp-4)&0xffffffff, 4, 0, 0x12d76)] * 2)
            self.assertEqual(missing, [])
            self.assertEqual(bad.s0, 0x12d76)
            self.assertNotEqual(bad.s0, state.s0)

    def test_halfword_read_wrap_and_missing_second_byte(self):
        mem = dict(self.mem)
        mem.update({0x40a7: 0, 0xffffffff: 1, 0: 0})
        original = mem.copy()
        def provider(r, _mem):
            r['sp'] = 0xffffffeb
        out = self.run_case(mem, provider)
        self.assertEqual(out['next']['events'][-1], ('read16', 0xffffffff, 1))
        self.assertEqual(out['next']['registers']['a4'], 1)
        self.assertEqual(out['next']['registers']['a5'], 1)
        self.assertEqual(out['next']['registers']['ra'], 0x12a26)
        self.assertEqual(out['next']['pc'], 0x821e)
        self.assertEqual(mem, original)
        del mem[0]
        original = mem.copy()
        with self.assertRaisesRegex(ValueError, 'unmapped memory read at 0x00000000'):
            self.run_case(mem, provider)
        self.assertEqual(mem, original)

    def test_wrong_getter_negative_control(self):
        @C.CFUNCTYPE(None, C.POINTER(model.GetterState), model.LOAD, C.c_void_p)
        def wrong(s, load, ctx):
            s.contents.pc = s.contents.ra
            s.contents.a0 = 7
        mem = dict(self.mem); mem[0x40a7] = 9
        out = model.compose(self.image, self.regs, mem, lambda *_: None, self.entry.entry, wrong)
        self.assertNotEqual(out['getter']['registers']['a0'], 9)
        self.assertNotEqual(out['getter']['events'][-1], ('load', 0x40a7, 1, 9))


class CppTests(Tests):
    CPP = True


if __name__ == '__main__':
    unittest.main()
