"""Execute linked selector instructions and compare against compiled projection.c."""
import ctypes
import random
import tempfile
import time
import unittest
from pathlib import Path
import subprocess

import existing_link_probe as link
import test_projection as projection
import test_getter_composition as ref

MASK = 0xffffffff


def signed(x, n):
    return x - (1 << n) if x & (1 << (n - 1)) else x


def execute(code, regs, memory):
    r, mem, events = list(regs), dict(memory), []
    pc = 0xab7c
    def load(addr, n):
        addr &= MASK
        v = sum(mem[(addr+i)&MASK] << (8*i) for i in range(n))
        events.append(('read', addr, n, v))
        return v
    def store(addr, n, v):
        addr &= MASK
        v &= (1 << (8*n))-1
        for i in range(n): mem[(addr+i)&MASK] = (v >> (8*i)) & 255
        events.append(('write', addr, n, v))
    for _ in range(100):
        try:
            h = code[pc] | code[pc+1] << 8
            width = 4 if h & 3 == 3 else 2
            ins = h if width == 2 else h | code[pc+2] << 16 | code[pc+3] << 24
        except KeyError as exc: raise ValueError('unmapped fetch %#x' % pc) from exc
        if pc == 0xaba8:
            if width != 4 or ins & 127 != 0x6f or (ins >> 7) & 31 != 1:
                raise ValueError('invalid call instruction at 0xaba8')
            off = ((ins>>31)&1)<<20 | ((ins>>12)&255)<<12 | ((ins>>20)&1)<<11 | ((ins>>21)&1023)<<1
            return r, mem, [pc, (pc+signed(off,21))&MASK, 1], events
        if pc == 0xabbe:
            rs1, rs2 = (ins >> 7) & 31, (ins >> 2) & 31
            if width != 2 or ins & 0xf003 != 0x8002 or rs1 != 1 or rs2 != 0:
                raise ValueError('invalid ret instruction at 0xabbe')
            return r, mem, [pc, r[rs1]&~1, 2], events
        here = pc; pc = (pc + width) & MASK
        rd = (ins >> 7) & 31
        if width == 2:
            q, f = ins & 3, ins >> 13
            imm = signed(((ins >> 2)&31) | ((ins >> 12)&1)<<5, 6)
            if q == 1 and f == 0 and rd: r[rd] = (r[rd]+imm)&MASK
            elif q == 1 and f == 2 and rd: r[rd] = imm&MASK
            elif q == 2 and f == 6:  # c.swsp
                off = ((ins >> 9)&15)<<2 | ((ins >> 7)&3)<<6
                store(r[2]+off, 4, r[(ins >> 2)&31])
            elif q == 2 and f == 2 and rd:  # c.lwsp
                off = ((ins >> 12)&1)<<5 | ((ins >> 4)&7)<<2 | ((ins >> 2)&3)<<6
                r[rd] = load(r[2]+off, 4)
            elif q == 2 and (ins & 0xf003) == 0x8002 and rd and (ins >> 2)&31:
                r[rd] = r[(ins >> 2)&31]
            elif q == 2 and (ins & 0xf07f) == 0x8002 and rd:
                pc = r[rd]&~1
            elif q == 1 and f in (6, 7):
                off = ((ins>>12)&1)<<8 | ((ins>>10)&3)<<3 | ((ins>>5)&3)<<6 | ((ins>>3)&3)<<1 | ((ins>>2)&1)<<5
                if (r[8+((ins>>7)&7)] == 0) == (f == 6): pc = (here+signed(off,9))&MASK
            elif q == 1 and f == 5:
                off = ((ins>>12)&1)<<11 | ((ins>>11)&1)<<4 | ((ins>>9)&3)<<8 | ((ins>>8)&1)<<10 | ((ins>>7)&1)<<6 | ((ins>>6)&1)<<7 | ((ins>>3)&7)<<1 | ((ins>>2)&1)<<5
                pc = (here+signed(off,12))&MASK
            else: raise ValueError('unsupported compressed %#x at %#x' % (ins, here))
        else:
            op, f = ins&127, (ins>>12)&7
            a, b = (ins>>15)&31, (ins>>20)&31
            if op == 0x17: r[rd] = (here+(ins&0xfffff000))&MASK
            elif op == 0x13 and f == 0: r[rd] = (r[a]+signed(ins>>20,12))&MASK
            elif op == 3 and f == 4: r[rd] = load(r[a]+signed(ins>>20,12),1)
            elif op == 0x23 and f == 0: store(r[a]+signed((ins>>25)<<5 | (ins>>7)&31,12),1,r[b])
            elif op == 0x63 and f in (0,1,6,7):
                off = ((ins>>31)&1)<<12 | ((ins>>7)&1)<<11 | ((ins>>25)&63)<<5 | ((ins>>8)&15)<<1
                yes = {0:r[a]==r[b], 1:r[a]!=r[b], 6:r[a]<r[b], 7:r[a]>=r[b]}[f]
                if yes: pc = (here+signed(off,13))&MASK
            elif op == 0x6f:
                off = ((ins>>31)&1)<<20 | ((ins>>12)&255)<<12 | ((ins>>20)&1)<<11 | ((ins>>21)&1023)<<1
                r[rd] = pc; pc = (here+signed(off,21))&MASK
            else: raise ValueError('unsupported %#x at %#x' % (ins, here))
        r[0] = 0
    raise ValueError('instruction budget')


class ExistingExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='existing-exec-')
        work = Path(cls.tmp.name)
        cls.codes = {}
        image = link.BIN.read_bytes()
        ref.decode_getter(image)
        for mode in ('c','cpp'):
            link.probe(mode, work)
            elf = link.ELF(work / (mode+'.elf'))
            code = {}
            for i in range(len(link.NAMES)):
                sec = elf.byname['.region%d' % i]
                code.update({sec['address']+j:b for j,b in enumerate(elf.data(sec))})
            code.update({pc:image[pc-0x8000] for pc in range(0x8202,0x820c)})
            cls.codes[mode] = code
        cls.dlls = {}
        for opt in ('/Od','/O2'):
            dll = work / ('projection'+opt[1:]+'.dll')
            bat = work / 'build.cmd'
            bat.write_text('@call "'+str(projection.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD /TC /std:c11 '+opt+' "'+str(projection.HERE / 'projection.c')+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n', encoding='utf-8')
            subprocess.run(['cmd.exe','/d','/c',str(bat)],cwd=work,check=True,stdout=subprocess.DEVNULL)
            cls.dlls[opt] = ctypes.CDLL(str(dll))

    @classmethod
    def tearDownClass(cls):
        for dll in cls.dlls.values(): ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for attempt in range(10):
            try: cls.tmp.cleanup(); break
            except PermissionError:
                if attempt == 9: raise
                time.sleep(.2)

    def test_execution(self):
        cases = [(0x1000,c,k,v,0x12345679) for c in list(range(256))+[256,0x80000000,MASK] for k in (c&255,(c+1)&255) for v in (0,1,255)]
        cases += [(0x1000,7,6,v,0x12345678) for v in range(256)]
        cases += [(sp,42,9,v,ra) for sp in [0,1,4,8,12,15,16,0xfffffff8,MASK]+[(a+i)&MASK for a in (ref.G,ref.A) for i in range(1,13)] for v in (0,1,255) for ra in (0,1,0xfffffffe,MASK,0xab96,0xab97)]
        cases += [(0x1000,1,2,1,3),(0x1000,3,2,1,2)]
        seen = set()
        for sp, choice, current, value, ra in cases:
            rng = random.Random(sp ^ choice ^ (value<<9) ^ ra)
            regs = [rng.getrandbits(32) for _ in range(32)]
            regs[0]=0; regs[2]=sp; regs[10]=choice; regs[1]=ra
            mem = {ref.A:current,ref.G:value,(ref.G+1)&MASK:value^255}
            for mode, code in self.codes.items():
                result = execute(code,regs,mem)
                seen.add(result[2][2])
                for opt,dll in self.dlls.items():
                    self.assertEqual(result,projection.execute(dll,regs,mem),(mode,opt,sp,choice,current,value,ra))
        self.assertEqual(seen,{1,2})

    def test_real_elf_instruction_mutation(self):
        regs = [0]*32; regs[2]=0x1000; regs[10]=1; regs[1]=0x1235
        mem = {ref.A:2,ref.G:1}
        for mode, code in self.codes.items():
            # Patch an instruction in a copy of the actual linked ELF, then fetch it.
            path = Path(self.tmp.name) / (mode+'.elf')
            elf = link.ELF(path)
            sec = next(s for s in elf.sections if s['address'] <= 0xab9a < s['address']+s['size'])
            raw = bytearray(path.read_bytes())
            off = sec['offset'] + 0xab9a - sec['address']
            self.assertEqual(raw[off], 0x60)
            raw[off] = 0x50  # addi a0,zero,150 -> addi a0,zero,149
            patched = Path(self.tmp.name) / (mode+'-mutant.elf')
            patched.write_bytes(raw)
            changed = link.ELF(patched)
            mutant = dict(code)
            for i in range(len(link.NAMES)):
                region = changed.byname['.region%d' % i]
                mutant.update({region['address']+j:b for j,b in enumerate(changed.data(region))})
            want = projection.execute(self.dlls['/O2'],regs,mem)
            self.assertEqual(execute(code,regs,mem),want)
            self.assertNotEqual(execute(mutant,regs,mem),want)

    def test_boundary_instruction_mutations(self):
        regs = [0]*32; regs[2]=0x1000; regs[10]=1; regs[1]=0x1235
        mem = {ref.A:2,ref.G:1}
        for mode, code in self.codes.items():
            path = Path(self.tmp.name) / (mode+'.elf')
            elf = link.ELF(path)
            for address, byte_index, bit in ((0xaba8, 2, 0x20), (0xabbe, 0, 0x04)):
                with self.subTest(mode=mode, address=hex(address)):
                    sec = next(s for s in elf.sections if s['address'] <= address and address+byte_index < s['address']+s['size'])
                    raw = bytearray(path.read_bytes())
                    raw[sec['offset'] + address - sec['address'] + byte_index] ^= bit
                    patched = Path(self.tmp.name) / (mode+'-boundary-%x.elf' % address)
                    patched.write_bytes(raw)
                    changed = link.ELF(patched)
                    mutant = dict(code)
                    for i in range(len(link.NAMES)):
                        region = changed.byname['.region%d' % i]
                        mutant.update({region['address']+j:b for j,b in enumerate(changed.data(region))})
                    if address == 0xaba8:
                        want = projection.execute(self.dlls['/O2'],regs,mem)
                        actual = execute(mutant,regs,mem)
                        self.assertEqual(execute(code,regs,mem), want)
                        self.assertEqual(actual[2][0], address)
                        self.assertNotEqual(actual[2][1], want[2][1], 'mutated JAL target must differ')
                        self.assertEqual(actual[:2], want[:2])
                        self.assertEqual(actual[3], want[3])
                        self.assertNotEqual(actual, want)
                    else:
                        # Equal selector input reaches the return boundary.
                        ret_regs = list(regs); ret_regs[10] = mem[ref.A]
                        self.assertEqual(execute(code,ret_regs,mem), projection.execute(self.dlls['/O2'],ret_regs,mem))
                        with self.assertRaisesRegex(ValueError, 'invalid ret instruction at 0xabbe'):
                            execute(mutant,ret_regs,mem)

if __name__ == '__main__': unittest.main()
