import ctypes as C
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import sys

import model

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('entry_test', ROOT / 'experiments/v4160-record-dispatch-entry-next/test.py')
entry_test = importlib.util.module_from_spec(spec)
_previous_bytecode = sys.dont_write_bytecode
try:
    sys.dont_write_bytecode = True
    spec.loader.exec_module(entry_test)
finally:
    sys.dont_write_bytecode = _previous_bytecode


class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = model.response.BIN.read_bytes()
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.lib = entry_test.compile_dll(cls.tmp.name, False)

    @classmethod
    def tearDownClass(cls):
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]
        kernel.FreeLibrary.restype = C.c_int
        if not kernel.FreeLibrary(cls.lib._handle):
            raise OSError('FreeLibrary failed')
        cls.tmp.cleanup()

    def setUp(self):
        self.regs = dict(sp=0x1000, s0=0x11111111, s3=0x2000, a0=1, a1=2,
                         a2=3, a4=4, a5=5, ra=6, extra=0x99)
        self.mem = {0x100e: 85, 0x204c: 0x35, 0x204d: 0x12, 0x204e: 0, 0x204f: 0}

    def test_accepted_edits_aliases_and_wrap(self):
        # New SP=0x1016 makes the first entry store overwrite the original
        # response discriminator; SP=4 wraps the saved words across zero.
        for sp in (0x3000, 0x1016, 4, 0xfffffff0):
            with self.subTest(sp=sp):
                def provider(r, mem):
                    r.update(sp=sp, s0=0xa1b2c3d4, a1=0xdeadbeef, extra=0x77)
                    mem[(sp - 8) & 0xffffffff] = 0xee
                    mem[(sp + 26) & 0xffffffff] = 0xdd
                    mem[0x7000] = 0xab
                out = model.compose(self.image, self.regs, self.mem, provider, self.lib.entry)
                response, actual = out['response'], out['entry']
                m = 0xffffffff
                expected_regs = dict(self.regs, sp=(sp-48)&m, s0=(sp+20)&m,
                                     a0=(sp+20)&m, a1=0xdeadbeef, a2=12,
                                     a4=85, a5=86, ra=0x12a14, extra=0x77)
                expected_events = [((sp-8)&m, 4, 0xa1b2c3d4), ((sp-4)&m, 4, 0x12d76)]
                expected_mem = dict(self.mem)
                expected_mem[(sp-8)&m] = 0xee
                expected_mem[(sp+26)&m] = 0xdd
                expected_mem[0x7000] = 0xab
                expected_mem[(sp+26)&m] = 86
                expected_mem[(sp+31)&m] = 0
                expected_pre_entry = expected_mem.copy()
                for addr, width, value in expected_events:
                    for j in range(width):
                        expected_mem[(addr+j)&m] = (value >> (8*j)) & 255
                self.assertEqual(response['pc'], 0x12a08)
                self.assertEqual(response['provider_call']['target'], 0x1234)
                self.assertEqual(response['registers']['sp'], sp)
                self.assertEqual(response['registers']['s0'], 0xa1b2c3d4)
                self.assertEqual(response['writes'], [(0x12d6a, (sp+26)&m, 86), (0x12d6e, (sp+31)&m, 0)])
                self.assertEqual(actual['pc'], 0x81aa)
                self.assertEqual(actual['registers'], expected_regs)
                self.assertEqual(actual['events'], expected_events)
                self.assertEqual(actual['pre_entry_memory'], expected_pre_entry)
                self.assertEqual(actual['memory'], expected_mem)
                self.assertIs(actual['memory'], response['memory'])
                self.assertEqual(self.mem[0x100e], 85)

    def test_entry_decoder_oracle_and_wrong_entry_control(self):
        code = self.image[0x12a08-0x8000:0x12a14-0x8000]
        self.assertEqual(hashlib.sha256(code).hexdigest(), entry_test.SPAN)
        rows = entry_test.decode(code)
        self.assertEqual(rows, entry_test.EXPECTED)
        out = model.compose(self.image, self.regs, self.mem, lambda *_: None, self.lib.entry)
        response, actual = out['response'], out['entry']
        memory = actual['pre_entry_memory'].copy()
        r = response['registers']
        expected, trace = entry_test.oracle(rows, (r['sp'], r['s0'], r['ra'], r['a0']), memory)
        got = actual['registers']
        self.assertEqual(tuple(got[k] for k in ('sp','s0','ra','a0')) + (actual['pc'],), expected)
        self.assertEqual(actual['events'], trace)
        self.assertEqual(actual['memory'], memory)
        self.assertNotEqual(actual['pre_entry_memory'], actual['memory'])
        # A supplied wrong implementation is not automatically rejected by compose.
        @C.CFUNCTYPE(None, C.POINTER(model.State), model.STORE, C.c_void_p)
        def wrong_entry(state, store, ctx):
            pass
        mutant = model.compose(self.image, self.regs, self.mem, lambda *_: None, wrong_entry)
        self.assertNotEqual(mutant['entry']['events'], trace)
        self.assertNotEqual(mutant['entry']['pc'], expected[-1])

    def test_provider_adds_or_removes_s0(self):
        regs = dict(self.regs)
        del regs['s0']
        calls = []
        def add(r, mem):
            calls.append('add')
            r['s0'] = 0x12345678
        result = model.compose(self.image, regs, self.mem, add, self.lib.entry)
        self.assertEqual(calls, ['add'])
        self.assertEqual(result['entry']['events'][0][2], 0x12345678)
        def remove(r, mem):
            calls.append('remove')
            del r['s0']
        with self.assertRaisesRegex(ValueError, 'missing register s0'):
            model.compose(self.image, self.regs, self.mem, remove, self.lib.entry)
        self.assertEqual(calls, ['add', 'remove'])

    def test_rejection_never_dispatches(self):
        self.mem[0x100e] = 84
        def forbidden(*args):
            self.fail('provider or dispatcher invoked')
        out = model.compose(self.image, self.regs, self.mem, forbidden, forbidden)
        self.assertIsNone(out['entry'])
        self.assertEqual(out['response']['pc'], 0x12cee)
        self.assertEqual(out['response']['memory'], self.mem)
        self.assertEqual(out['response']['writes'], [])

    def test_unmapped_reads_and_unmapped_stores(self):
        for address in (0x100e, 0x204c, 0x204d, 0x204e, 0x204f):
            mem = dict(self.mem)
            del mem[address]
            with self.subTest(address=address), self.assertRaisesRegex(ValueError, 'unmapped memory read'):
                model.compose(self.image, self.regs, mem, lambda *_: self.fail('provider'), self.lib.entry)
        out = model.compose(self.image, self.regs, self.mem, lambda *_: None, self.lib.entry)
        self.assertEqual(out['entry']['memory'][0xff8], 0x11)
        self.assertEqual(out['entry']['memory'][0xffc], 0x76)

    def test_entry_store_error_is_not_silently_ignored(self):
        original_run = model.response.run
        for failing_address in (0xff9, 0xffc):
            with self.subTest(address=failing_address):
                writes = []
                class FailingMap(dict):
                    def __setitem__(self, address, value):
                        writes.append(address)
                        if address == failing_address:
                            raise RuntimeError('synthetic store failure')
                        super().__setitem__(address, value)
                def inject(*args):
                    result = original_run(*args)
                    result['memory'] = FailingMap(result['memory'])
                    return result
                with mock.patch.object(model.response, 'run', side_effect=inject):
                    with self.assertRaisesRegex(RuntimeError, 'synthetic store failure'):
                        model.compose(self.image, self.regs, self.mem, lambda *_: None, self.lib.entry)
                self.assertEqual(writes[-1], failing_address)
                self.assertEqual(writes.count(failing_address), 1)

    def test_pin_and_missing_s0(self):
        bad = bytearray(self.image)
        bad[0] ^= 1
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            model.compose(bad, self.regs, self.mem, lambda *_: None, self.lib.entry)
        regs = dict(self.regs)
        del regs['s0']
        with self.assertRaisesRegex(ValueError, 'missing register s0'):
            model.compose(self.image, regs, self.mem, lambda *_: None, self.lib.entry)


if __name__ == '__main__':
    unittest.main()
