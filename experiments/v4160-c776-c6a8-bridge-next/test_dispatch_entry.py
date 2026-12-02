"""Bounded synthetic bridge to compiled dispatcher entry; not continuous CPU."""
import ctypes as C
from hashlib import sha256
from pathlib import Path
import tempfile
import time
import sys
import unittest

import test_bridge as bridge

entry_test = bridge.load('dispatch_entry_12a08_bridge',
    bridge.ROOT/'experiments/v4160-record-dispatch-entry-next/test.py')
MASK = 0xffffffff


class RetryingTempDirectory(tempfile.TemporaryDirectory):
    def cleanup(self):
        for attempt in range(20):
            try:
                return super().cleanup()
            except PermissionError:
                if attempt == 19: raise
                time.sleep(0.1)


def invoke_entry(lib, initial, mem):
    events=[]; errors=[]
    @entry_test.CALLBACK
    def store(_ctx,address,width,value):
        if errors: return
        try:
            events.append((address,width,value))
            mem.write(address,width,value)
        except Exception as exc:
            errors.append(exc)
    cstate=entry_test.State(*initial,0x12a08)
    lib.entry(C.byref(cstate),store,None)
    if errors: raise errors[0]
    got=tuple(getattr(cstate,name) for name in ('sp','s0','ra','a0','pc'))
    return got,events


class DispatchEntryBridge(unittest.TestCase):
    def test_original_tail_to_entry_c_and_decoded_projection(self):
        image=bridge.IMAGE.read_bytes()
        self.assertEqual(sha256(image).hexdigest(),bridge.DIGEST)
        code=image[0xc776-0x8000:0xc798-0x8000]
        raw=image[0x12a08-0x8000:0x12a14-0x8000]
        self.assertEqual(sha256(raw).hexdigest(),entry_test.SPAN)
        rows=entry_test.decode(raw)
        self.assertEqual(rows,entry_test.EXPECTED)
        altered=bytearray(raw); altered[2] ^= 4
        self.assertNotEqual(entry_test.decode(altered),rows)
        for cpp in (False,True):
            with self.subTest(cpp=cpp), RetryingTempDirectory() as tmp:
                lib=entry_test.compile_dll(tmp,cpp)
                try:
                    obj,p=0x2000c290,0x20004000
                    # In the second case dispatcher stores alias object bytes.
                    for sp in (0x20008000,obj+8,p+8,4):
                        with self.subTest(sp=sp):
                            data={obj+i:v for i,v in enumerate((0,0,1,0,0,0,0,0x85,0xac))}
                            bridge.put32(data,0x4004c,0x1235)
                            regs=[0]*32
                            regs[1],regs[2],regs[3],regs[8],regs[10]=0x12345679,sp,p-220,0xaabbccdd,0xdeadbeef
                            mem=bridge.SharedMemory(data)
                            state,pc,kind=bridge.entry.execute(code,0xc776,regs,mem)
                            self.assertEqual((pc,kind),(0x1234,'jalr'))
                            mem.write32(p,0x12340600); mem.write32(p+4,0x605a)
                            state,pc,kind=bridge.entry.execute(code,0xc78a,state,mem)
                            self.assertEqual((pc,kind),(0xc6a8,'jump'))
                            state,pc,kind=bridge.decode.execute(image,state,mem)
                            self.assertEqual((pc,kind),(0x12a08,'tail'))
                            initial=(state[2],state[8],state[1],state[10])
                            saved = 0x605a if sp==p+8 else 0x12345679
                            self.assertEqual(initial,(sp,0xaabbccdd,saved,obj))
                            # Explicit upstream expectation precedes the C projection.
                            upstream=dict(data)
                            bridge.put32(upstream,(sp-4)&MASK,0x12345679)
                            bridge.put32(upstream,p,0x12340600)
                            bridge.put32(upstream,p+4,0x605a)
                            upstream.update({obj+4:0x34,obj+5:0x12,obj+6:0x5a,obj+8:0xaf})
                            self.assertEqual(mem.bytes,upstream)
                            self.assertEqual(mem.events,[('read',0x4004c,4,0x1235),
                                ('write',(sp-4)&MASK,4,0x12345679),('write',p,4,0x12340600),
                                ('write',p+4,4,0x605a),('read',(sp-4)&MASK,4,saved)] +
                                [('read',p,4,0x12340600)]*3 + [('read',p+4,4,0x605a),
                                ('write',obj+4,1,0x34),('write',obj+5,1,0x12),
                                ('write',obj+6,1,0x5a),('read',p+4,4,0x605a),
                                ('read',obj+2,1,1),('read',p+4,4,0x605a),
                                ('read',obj+8,1,0xac),('write',obj+8,1,0xaf)])
                            before=dict(mem.bytes)
                            projected_mem=before.copy()
                            expected,projected_events=entry_test.oracle(rows,initial,projected_mem)
                            expected_events=[((sp-8)&MASK,4,0xaabbccdd),((sp-4)&MASK,4,saved)]
                            self.assertEqual(expected_events,projected_events)
                            self.assertEqual(expected,((sp-48)&MASK,obj,0x12a14,obj,0x81aa))
                            got,events=invoke_entry(lib,initial,mem)
                            self.assertEqual((got,events,mem.bytes),(expected,expected_events,projected_mem))
                            if sp==0x20008000:
                                class FailingMemory(bridge.SharedMemory):
                                    def __init__(self, values):
                                        super().__init__(values); self.attempts=[]
                                    def write(self,address,width,value):
                                        self.attempts.append(address)
                                        raise RuntimeError('injected store failure')
                                failing=FailingMemory(before)
                                with self.assertRaisesRegex(RuntimeError,'injected store failure'):
                                    invoke_entry(lib,initial,failing)
                                # The second C callback must not reach memory.
                                self.assertEqual(failing.attempts,[(sp-8)&MASK])
                                self.assertEqual(failing.bytes,before)
                            if sp==obj+8:
                                # The entry's two word stores overwrite the record,
                                # including bytes the preceding decoder had written.
                                self.assertEqual([mem.bytes[obj+i] for i in range(9)],
                                    [0xdd,0xcc,0xbb,0xaa,0x79,0x56,0x34,0x12,0xaf])
                finally:
                    kernel=C.WinDLL('kernel32',use_last_error=True)
                    kernel.FreeLibrary.argtypes=[C.c_void_p]
                    kernel.FreeLibrary.restype=C.c_int
                    if not kernel.FreeLibrary(lib._handle):
                        current=sys.exc_info()[1]
                        if current is None: raise OSError('FreeLibrary failed')
                        current.add_note('Additionally, FreeLibrary failed')


if __name__=='__main__':
    unittest.main()
