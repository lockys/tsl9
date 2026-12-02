import sys
sys.dont_write_bytecode = True
import ctypes as C
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import model

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/v4160-record-dispatch-entry-next'))
import test as entry_test
import test_81aa as getter_test
import test_next_12a14 as next_test
import test_predicate_821e as predicate_test
import test_after_821e as after_test
import test_after_provider_12a50 as post_provider_test

spec = importlib.util.spec_from_file_location('writer_chain_probe', ROOT / 'experiments/v4160-peripheral-bank-next/full_composition_test.py')
writer = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = writer
spec.loader.exec_module(writer)

class Cases(unittest.TestCase):
    CPP = False
    @classmethod
    def setUpClass(cls):
        cls.image = model.base.base.response.BIN.read_bytes()
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.libs = [entry_test.compile_dll(cls.tmp.name, cls.CPP), getter_test.build(cls.tmp.name, cls.CPP), next_test.build(cls.tmp.name, cls.CPP), predicate_test.build(cls.tmp.name, cls.CPP), after_test.build(cls.tmp.name, cls.CPP)]
        cls.post_provider = post_provider_test.build(cls.tmp.name, cls.CPP)
        cls.writer_libs = [writer.build(Path(cls.tmp.name), name, cls.CPP, 'Od') for name in
                           ('bank.c', 'next_fragment.c', 'branch_model.c', 'tail_model.c', 'pack_model.c')]
        writer.configure(cls.writer_libs)
    @classmethod
    def tearDownClass(cls):
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]
        for lib in cls.libs + [cls.post_provider] + cls.writer_libs:
            if not kernel.FreeLibrary(lib._handle):
                raise OSError('FreeLibrary failed')
        cls.tmp.cleanup()
    def setup_case(self, index=1, flag=0, table=1):
        regs = dict(sp=0x1000, s0=0x11111111, s3=0x2000, gp=0x4000, a0=1, a1=2, a2=3, a4=4, a5=5, ra=6)
        mem = {0x100e:85, 0x204c:0x35, 0x204d:0x12, 0x204e:0, 0x204f:0, 0x40a7:index, 0x4054:0, 0x4055:0x50, 0x4056:0, 0x4057:0, 0x5004:flag, 0x40c1:table}
        return regs, mem
    def run_case(self, regs, mem, provider=lambda *_: None, image=None):
        e,g,n,p,a = self.libs
        return model.compose(self.image if image is None else image, regs, mem, provider, e.entry, g.getter_81aa, n.next_12a14, p.predicate_821e, a.after_821e)
    def test_predicate_false_restore_boundaries(self):
        for flag, table, result in ((8,1,0),(0,3,0)):
            with self.subTest(flag=flag, table=table):
                regs, mem = self.setup_case(flag=flag, table=table)
                # The response passes its stack buffer at 0x1014 as entry a0.
                mem[0x101f] = 1
                before = mem.copy()
                out = self.run_case(regs, mem)
                self.assertEqual(out['predicate']['registers']['a0'], result)
                self.assertEqual(out['predicate']['pc'], 0x12a26)
                self.assertEqual(out['after']['pc'], 0x12d76)
                self.assertEqual((out['after']['registers']['sp'], out['after']['registers']['s0'],
                                  out['after']['registers']['ra']), (0x1000, 0x11111111, 0x12d76))
                expected = [('read',0x4054,4,0x5000),('read',0x5004,1,flag)]
                if not flag:
                    expected.append(('read',0x40c1,1,table))
                self.assertEqual(out['predicate']['events'][-len(expected):], expected)
                self.assertIs(out['predicate']['memory'], out['after']['memory'])
                self.assertEqual(mem,before)
    def test_indirect_and_order(self):
        regs, mem = self.setup_case()
        mem.update({0x101f:0,0x1014:0x34,0x1015:0x12,0x1016:0x56,0x4004c:0x79,0x4004d:0x56,0x4004e:0x34,0x4004f:0x12})
        out = self.run_case(regs,mem)
        self.assertEqual(out['after']['pc'],0x12345678)
        self.assertEqual(out['after']['registers']['ra'],0x12a50)
        self.assertEqual(out['after']['events'][-7:], [('read',0x101f,1,0),('read',0x1014,2,0x1234),('read',0x1016,1,0x56),('write',0xfe4,2,0),('write',0xfdc,4,0x1234),('write',0xfe6,1,0x56),('read',0x4004c,4,0x12345679)])
    def test_synthetic_indirect_provider_return_to_next_call(self):
        # The provider is not executed: explicitly inject its arbitrary returned
        # registers, then compare the real compiled continuation to BIN decoding.
        rows = post_provider_test.decode(self.image[0x12a50-0x8000:0x12a5e-0x8000])
        for sp in (0xfd0, 0x1000, 0xfffffff8):
            with self.subTest(sp=sp):
                regs, mem = self.setup_case()
                mem.update({0x1014:0x34, 0x1015:0x12, 0x1016:0x56,
                            0x4004c:0x79, 0x4004d:0x56, 0x4004e:0x34, 0x4004f:0x12})
                out = self.run_case(regs, mem)
                self.assertEqual(out['after']['pc'], 0x12345678)
                self.assertEqual(out['after']['registers']['ra'], 0x12a50)
                # Represent all 32 registers explicitly, including provider edits.
                r = [(0x10203040 + i * 0x10101) & 0xffffffff for i in range(32)]
                r[0], r[2], r[8], r[1] = 0, sp, 0xcafebabe, 0x12a50
                shared = out['after']['memory'].copy()
                expected = post_provider_test.execute(rows, r, shared.copy())
                state = post_provider_test.State((C.c_uint32 * 32)(*r), 0x12a50)
                events = []
                @post_provider_test.MEM
                def callback(_ctx, addr, width, write, value):
                    events.append((addr, width, write, value))
                    return 0
                self.post_provider.after_provider_12a50(C.byref(state), callback, None)
                self.assertEqual((tuple(state.r), state.pc, events, shared), expected)
                self.assertEqual((state.r[10], state.r[11], state.r[1], state.pc),
                                 (0x40006400, (sp+12)&0xffffffff, 0x12a5e, 0x18ca4))
                # Model two explicit writes by the unexecuted provider; verify
                # the selected writer later observes them at source+8/+9.
                before_provider_writes = shared.copy()
                if sp == out['after']['registers']['sp']:
                    self.assertEqual(state.r[11], 0xfdc)
                    self.assertEqual([shared[state.r[11] + i] for i in range(4)], [0x34, 0x12, 0, 0])
                    self.assertEqual(shared[state.r[11] + 10], 0x56)
                for offset, value in ((20, 0xa5), (21, 0xb6)):
                    shared[(sp + offset) & 0xffffffff] = value
                # Continue into the five writer projections using this returned
                # RAM; status reads are synthetic, and absent bytes read as zero.
                writer_rows = [writer.b.decode_contract(self.image), writer.n.contract(self.image),
                               writer.r.contract(self.image), writer.t.contract(self.image),
                               writer.p.contract(self.image)]
                for statuses, selected in (((0, 0, 0), 4), ((1 << 26,), 0),
                                           ((0, 1 << 27), 1), ((0, 0, 1 << 28), 2)):
                    expected_writer = writer.execute(writer_rows, None, state.r[10], state.r[11],
                                                     statuses, shared, state.r[16])
                    actual_writer = writer.execute(writer_rows, self.writer_libs, state.r[10], state.r[11],
                                                   statuses, shared, state.r[16])
                    self.assertEqual(actual_writer, expected_writer)
                    self.assertEqual(actual_writer[1][0], selected)
                    self.assertEqual(actual_writer[2][0], ('R', 0x40006408, 4, statuses[0]))
                    if sp == 0xfd0 and selected == 0:
                        # Explicit witness derived from the individual writer
                        # projections, not a second CPU or hardware oracle.
                        self.assertEqual(actual_writer[1], (0, 0xfdc, 0, 0, 0xb7, 0x40006400, 0))
                        self.assertEqual(actual_writer[2], [
                            ('R',0x40006408,4,0x04000000), ('R',0x40006580,4,0),
                            ('W',0x40006580,4,0), ('R',0xfe4,1,0xa5), ('R',0xfe5,1,0xb6),
                            ('R',0xfe0,4,0), ('R',0x40006580,4,0), ('W',0x40006580,4,0xb7),
                            ('R',0xfe6,1,0x56), ('W',0xfe6,1,6), ('R',0x40006584,4,0),
                            ('W',0x40006584,4,0), ('R',0x40006584,4,0), ('W',0x40006584,4,6),
                            ('R',0xfe8,1,0), ('R',0xfe7,1,0), ('R',0xfe9,1,0), ('R',0xfea,1,0),
                            ('W',0x40006588,4,0), ('R',0xfec,1,0), ('R',0xfeb,1,0),
                            ('R',0xfed,1,0), ('R',0xfee,1,0), ('W',0x4000658c,4,0),
                            ('R',0x40006580,4,0xb7), ('W',0x40006580,4,0xb7)])
                        for address, value in ((0xfe6,6), (0x40006580,0xb7), (0x40006584,6)):
                            self.assertEqual(actual_writer[3][address], value)
                    if selected != 4:
                        self.assertEqual(actual_writer[0][1][3:5], (0xa5, 0xb6))
                        self.assertIn(('R', (sp+20)&0xffffffff, 1, 0xa5), actual_writer[2])
                        self.assertIn(('R', (sp+21)&0xffffffff, 1, 0xb6), actual_writer[2])
                        # Negative control: an off-by-one handoff must not read
                        # the provider's first byte as the first writer input.
                        wrong = writer.execute(writer_rows, self.writer_libs, state.r[10],
                                               (state.r[11]+1)&0xffffffff, statuses, shared, state.r[16])
                        self.assertEqual(wrong[0][1][3], 0xb6)
                        self.assertNotEqual(wrong[0][1][3:5], actual_writer[0][1][3:5])
                        if sp == 0xfffffff8:
                            # The writer's byte callback deliberately maps an
                            # absent input to zero; this is not a hardware read.
                            self.assertNotIn((sp+22)&0xffffffff, shared)
                            self.assertEqual(wrong[0][1][4], 0)
                    else:
                        self.assertEqual(actual_writer[3], shared)
                if sp == 0xfd0:
                    # The opposite branch retains injected a6 and reads the
                    # first source word rather than the word at source+4.
                    zero_input = shared.copy()
                    zero_input[sp+20], zero_input[sp+21] = 0, 0x42
                    expected_zero = writer.execute(writer_rows, None, state.r[10], state.r[11],
                                                   (1 << 26,), zero_input, state.r[16])
                    actual_zero = writer.execute(writer_rows, self.writer_libs, state.r[10], state.r[11],
                                                 (1 << 26,), zero_input, state.r[16])
                    self.assertEqual(actual_zero, expected_zero)
                    self.assertEqual(actual_zero[1], (0, 0xfdc, 0, 0, 0x46800043, 0x40006400, 0x10304050))
                    self.assertEqual(actual_zero[2][5:7], [('R',0xfdc,4,0x1234), ('R',0x40006580,4,0)])
                    self.assertNotIn(('R',0xfe0,4,0), actual_zero[2])
                    self.assertEqual(zero_input[sp+20], 0)
                self.assertEqual(out['after']['memory'], before_provider_writes)

    def test_continuation_store_aliases_indirect_target(self):
        regs, mem = self.setup_case()
        sp = 0x40070
        mem.update({sp+20:0x34, sp+21:0x12, sp+22:0x56,
                    0x4004c:0x79, 0x4004d:0x56, 0x4004e:0x34, 0x4004f:0x12})
        original = mem.copy()
        def provider(r, _mem):
            r['sp'] = sp
        out = self.run_case(regs, mem, provider)
        self.assertEqual(out['after']['events'][-7:], [
            ('read',sp+31,1,0), ('read',sp+20,2,0x1234),
            ('read',sp+22,1,0x56), ('write',sp-28,2,0),
            ('write',0x4004c,4,0x1234), ('write',sp-26,1,0x56),
            ('read',0x4004c,4,0x1234)])
        self.assertEqual(out['after']['pc'], 0x1234)
        self.assertEqual([out['after']['memory'][0x4004c+i] for i in range(4)], [0x34,0x12,0,0])
        self.assertEqual(mem, original)

    def test_callback_exceptions_propagate_after_c_returns(self):
        # Inject invalid data after the preceding stages, at the two callbacks.
        for address in (0x4054, 0x1014):
            with self.subTest(address=address):
                regs, mem = self.setup_case()
                mem.update({0x1014:0x34, 0x1015:0x12, 0x1016:0x56,
                            0x4004c:0x79, 0x4004d:0x56, 0x4004e:0x34, 0x4004f:0x12})
                original = model.base.compose
                def inject(*args):
                    out = original(*args)
                    out['next']['memory'][address] = 'not a byte'
                    return out
                with mock.patch.object(model.base, 'compose', side_effect=inject):
                    with self.assertRaises(TypeError):
                        self.run_case(regs, mem)

    def test_alias_and_missing_after(self):
        regs, mem = self.setup_case()
        def provider(r, m):
            r['gp'] = 0xfa4
            m[0x104b] = 1
            m[0x11111115] = 8
        out = self.run_case(regs, mem, provider)
        self.assertEqual(out['predicate']['events'][-2:], [('read',0xff8,4,0x11111111),('read',0x11111115,1,8)])
        regs, mem = self.setup_case(table=1)
        with self.assertRaisesRegex(ValueError, 'unmapped memory read at 0x00001014'):
            self.run_case(regs, mem)

    def test_skip_missing_pin_and_wrap(self):
        regs, mem = self.setup_case()
        mem[0x40a7]=0; mem[0x1014]=2; mem[0x1015]=0
        out=self.run_case(regs,mem)
        self.assertEqual(out['next']['pc'],0x12a5e)
        self.assertIsNone(out['predicate']); self.assertIsNone(out['after'])
        regs, mem = self.setup_case(); del mem[0x4055]
        with self.assertRaisesRegex(ValueError,'unmapped memory read at 0x00004055'): self.run_case(regs,mem)
        regs, mem = self.setup_case(); del mem[0x5004]
        with self.assertRaisesRegex(ValueError,'unmapped memory read at 0x00005004'): self.run_case(regs,mem)
        regs, mem = self.setup_case(); del mem[0x40c1]
        with self.assertRaisesRegex(ValueError,'unmapped memory read at 0x000040c1'): self.run_case(regs,mem)
        regs, mem = self.setup_case(flag=8); del mem[0x40c1]
        self.assertEqual(self.run_case(regs,mem)['after']['pc'], 0x12d76)
        regs, mem = self.setup_case(); mem[0x100e]=84
        out = self.run_case(regs,mem,lambda *_: self.fail('rejected response called provider'))
        self.assertIsNone(out['entry']); self.assertIsNone(out['predicate']); self.assertIsNone(out['after'])
        bad=bytearray(self.image); bad[0]^=1
        with self.assertRaisesRegex(ValueError,'SHA-256'): self.run_case(regs,mem,image=bad)
        regs, mem = self.setup_case(flag=8)
        def provider(r,m):
            r['gp']=0xffffffad
            m[0x54]=1
            m[1]=0; m[2]=0x50; m[3]=0; m[4]=0
        out=self.run_case(regs,mem,provider)
        self.assertEqual(out['predicate']['events'][-2:], [('read',1,4,0x5000),('read',0x5004,1,8)])

class CppCases(Cases):
    CPP = True

if __name__ == '__main__':
    unittest.main()
