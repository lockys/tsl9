"""Synthetic shared-memory bridge; not a provider, ABI or hardware test."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DIGEST = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


entry = load('c776_slice_bridge', ROOT/'experiments/v4160-c776-offline/rv32_slice.py')
decode = load('c6a8_slice_bridge', ROOT/'experiments/v4160-record-decode-model-next/rv32.py')


class SharedMemory(decode.Memory):
    def read32(self, address):
        return self.read(address, 4)

    def write32(self, address, value):
        self.write(address, 4, value)


def put32(data, address, value):
    for i in range(4):
        data[(address+i)&MASK] = (value >> (8*i)) & 255


class Bridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = IMAGE.read_bytes()
        if sha256(cls.image).hexdigest() != DIGEST:
            raise ValueError('original BIN hash mismatch')
        cls.code = cls.image[0xc776-0x8000:0xc798-0x8000]
        if len(cls.code) != 34:
            raise ValueError('unexpected entry slice length')

    def test_shared_memory_provider_return(self):
        # The provider's writes are injected here; no provider code executes.
        # A second case overwrites saved ra, to verify that the resumed load
        # observes the same memory subsequently used by the decoder.
        for overwrite, enabled, dispatch in ((False, True, 1), (True, False, 1), (False, True, 0)):
            with self.subTest(overwrite=overwrite,enabled=enabled,dispatch=dispatch):
                p, initial_sp, obj = 0x20004000, 0x20008000, 0x2000c290
                original_ra, target = 0x12345679, 0x12340001
                data = {obj+i: value for i,value in enumerate([0,0,dispatch,0,0,0,0,0x85,0xac])}
                put32(data,0x4004c,target)
                regs = [0]*32
                regs[1],regs[2],regs[3],regs[10] = original_ra,initial_sp,p-220,0xdeadbeef
                memory = SharedMemory(data)
                state,pc,kind = entry.execute(self.code,0xc776,regs,memory)
                self.assertEqual((pc,kind),(target&~1,'jalr'))
                expected_state=regs[:]
                expected_state[1],expected_state[2],expected_state[10],expected_state[11],expected_state[12],expected_state[15] = 0xc78a,initial_sp-16,p,0xdeadbeef,7,target
                self.assertEqual(state,expected_state)
                self.assertEqual(memory.events,[('read',0x4004c,4,target),
                                                ('write',initial_sp-4,4,original_ra)])
                first = 0x12340600 if enabled else 0x12340000
                memory.write32(p,first)
                memory.write32(p+4,0x605a)
                saved = 0x76543211 if overwrite else original_ra
                if overwrite:
                    memory.write32(initial_sp-4,saved)
                state,pc,kind = entry.execute(self.code,0xc78a,state,memory)
                self.assertEqual((pc,kind),(0xc6a8,'jump'))
                expected_state[1],expected_state[2],expected_state[10] = saved,initial_sp,obj
                self.assertEqual(state,expected_state)
                pre = [('read',0x4004c,4,target),('write',initial_sp-4,4,original_ra),
                       ('write',p,4,first),('write',p+4,4,0x605a)]
                if overwrite: pre.append(('write',initial_sp-4,4,saved))
                pre.append(('read',initial_sp-4,4,saved))
                self.assertEqual(memory.events,pre)
                out,pc,kind = decode.execute(self.image,state,memory)
                final_data=dict(data)
                put32(final_data,initial_sp-4,saved)
                put32(final_data,p,first)
                put32(final_data,p+4,0x605a)
                if enabled:
                    expected = [('read',p,4,first)]*3 + [('read',p+4,4,0x605a),
                        ('write',obj+4,1,0x34),('write',obj+5,1,0x12),
                        ('write',obj+6,1,0x5a),('read',p+4,4,0x605a),
                        ('read',obj+2,1,dispatch)]
                    final_data.update({obj+4:0x34,obj+5:0x12,obj+6:0x5a})
                    expected_state[13]=1
                    if dispatch:
                        self.assertEqual((pc,kind),(0x12a08,'tail'))
                        expected += [('read',p+4,4,0x605a),('read',obj+8,1,0xac),('write',obj+8,1,0xaf)]
                        final_data[obj+8]=0xaf
                        expected_state[14],expected_state[15]=3,0xaf
                    else:
                        self.assertEqual((pc,kind),(saved&~1,'ret'))
                        expected_state[14],expected_state[15]=p,0
                else:
                    self.assertEqual((pc,kind),(saved&~1,'ret'))
                    expected = [('read',p,4,first)]
                    expected_state[14],expected_state[15]=p,0
                self.assertEqual(memory.events,pre+expected)
                self.assertEqual(memory.bytes,final_data)
                self.assertEqual(out,expected_state)

    def test_synthetic_provider_changes_live_sp_and_gp(self):
        # This arbitrary injected state is an adversarial input, not an ABI claim.
        obj, original_sp, live_sp, p = 0x2000c290, 0x20008000, 0xfffffffc, 0x1000
        data={obj+i:value for i,value in enumerate([0,0,0,0,0,0,0,0,0])}
        put32(data,0x4004c,0x1235)
        regs=[0]*32; regs[1],regs[2],regs[3]=0x76543211,original_sp,0x20004000-220
        mem=SharedMemory(data)
        state,pc,kind=entry.execute(self.code,0xc776,regs,mem)
        self.assertEqual((pc,kind),(0x1234,'jalr'))
        state[2],state[3]=live_sp,(p-220)&MASK
        mem.write32((live_sp+12)&MASK,0xabcdef03)
        mem.write32(p,0)  # disabled first gate
        state,pc,kind=entry.execute(self.code,0xc78a,state,mem)
        self.assertEqual((pc,kind),(0xc6a8,'jump'))
        self.assertEqual((state[1],state[2],state[3],state[10]),(0xabcdef03,12,p-220,obj))
        out,pc,kind=decode.execute(self.image,state,mem)
        self.assertEqual((pc,kind),(0xabcdef02,'ret'))
        expected=state[:]; expected[14],expected[15]=p,0
        self.assertEqual(out,expected)
        final_data=dict(data); put32(final_data,original_sp-4,0x76543211)
        put32(final_data,8,0xabcdef03); put32(final_data,p,0)
        self.assertEqual(mem.bytes,final_data)
        self.assertEqual(mem.events,[('read',0x4004c,4,0x1235),
            ('write',original_sp-4,4,0x76543211),('write',8,4,0xabcdef03),
            ('write',p,4,0),('read',8,4,0xabcdef03),('read',p,4,0)])

    def test_synthetic_saved_ra_aliases_decoder_source(self):
        # Entry's saved-ra write becomes the decoder's source word; the
        # provider writes only the following word. No actual SP reachability is implied.
        obj,sp = 0x2000c290,0x20008000
        p=sp-4; saved=0x12340600
        data={obj+i:value for i,value in enumerate([0,0,1,0,0,0,0,0x85,0xac])}
        put32(data,0x4004c,0x1235)
        regs=[0]*32; regs[1],regs[2],regs[3]=saved,sp,p-220
        mem=SharedMemory(data)
        state,pc,kind=entry.execute(self.code,0xc776,regs,mem)
        self.assertEqual((pc,kind),(0x1234,'jalr'))
        mem.write32(p+4,0x605a)
        state,pc,kind=entry.execute(self.code,0xc78a,state,mem)
        self.assertEqual((pc,kind),(0xc6a8,'jump'))
        out,pc,kind=decode.execute(self.image,state,mem)
        self.assertEqual((pc,kind),(0x12a08,'tail'))
        expected_regs=state[:]; expected_regs[13:16]=[1,3,0xaf]
        self.assertEqual(out,expected_regs)
        final_data=dict(data); put32(final_data,p,saved); put32(final_data,p+4,0x605a)
        final_data.update({obj+4:0x34,obj+5:0x12,obj+6:0x5a,obj+8:0xaf})
        self.assertEqual(mem.bytes,final_data)
        self.assertEqual(mem.events,[('read',0x4004c,4,0x1235),('write',p,4,saved),
            ('write',p+4,4,0x605a),('read',p,4,saved)] + [('read',p,4,saved)]*3 +
            [('read',p+4,4,0x605a),('write',obj+4,1,0x34),('write',obj+5,1,0x12),
             ('write',obj+6,1,0x5a),('read',p+4,4,0x605a),('read',obj+2,1,1),
             ('read',p+4,4,0x605a),('read',obj+8,1,0xac),('write',obj+8,1,0xaf)])


if __name__ == '__main__':
    unittest.main()
