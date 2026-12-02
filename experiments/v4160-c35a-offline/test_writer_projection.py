import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent

def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE/(name+'.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
p = load('probe'); m = load('writer_projection')

class WriterProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (p.ROOT/p.BIN).read_bytes()
        if hashlib.sha256(raw).hexdigest() != p.PINS[p.BIN]: raise RuntimeError('BIN identity')
        cls.writer = raw[m.START-0x8000:m.CALL-0x8000]
        cls.call = raw[m.CALL-0x8000:m.CALL-0x8000+4]
        cls.leaf = raw[m.LEAF-0x8000:m.LEAF-0x8000+10]
        if cls.writer.hex() != '411106c6970700202380a71a' or cls.call.hex() != 'ef30e02d' or cls.leaf != p.REF: raise RuntimeError('slice')

    def inputs(self, v, high, alias=False):
        r = [(0x87654321 ^ (i*0x1020304)) & m.MASK for i in range(32)]
        r[0] = 0; r[1] = 0x12345679; r[2] = p.ADDR+2 if alias else 0x80001000; r[10] = high | v
        stack = (r[2]-4)&m.MASK
        mem = {p.ADDR-1:0x71,p.ADDR:0x99,p.ADDR+1:0x72}
        for i in range(4): mem[(stack+i)&m.MASK] = (0xa0+i)
        return r, mem, stack

    def check(self, writer, leaf, v, high, alias=False):
        initial, memory, stack = self.inputs(v, high, alias)
        expected_mem = dict(memory)
        for i in range(4): expected_mem[stack+i] = (initial[1] >> (i*8)) & 255
        expected_mem[p.ADDR] = v
        events = (('write',0xbd70,stack,4,initial[1]),('write',0xbd76,p.ADDR,1,v),('read',0xc35e,p.ADDR,1))
        expected = initial.copy(); expected[1] = m.STOP; expected[2] = (initial[2]-16)&m.MASK; expected[15] = 0x2000bd72; expected[10] = v
        result = m.execute(writer, leaf, initial, memory)
        self.assertEqual(result,(m.STOP,tuple(expected),expected_mem,events,(0xbd6e,0xbd70,0xbd72,0xbd76,0xc35a,0xc35e,0xc362)))

    def test_all_values_and_high_bits(self):
        for v in range(256):
            for high in (0, 0xffffff00, 0x80000000, 0x12345600):
                for alias in (False, True): self.check(self.writer,self.leaf,v,high,alias)

    def test_boundary_and_faults(self):
        self.assertEqual(p.jal(self.call,m.CALL),0xf058)
        for alias in (False,True):
            r, mem, stack = self.inputs(0x82,0xabcdef00,alias)
            pc, regs, after, events, trace = m.execute(self.writer,self.leaf,r,mem,manual_getter=False)
            self.assertEqual((pc,regs[1],regs[2],regs[10],regs[15]),(m.CALL,r[1],r[2]-16,r[10],0x2000bd72))
            self.assertEqual(trace,(0xbd6e,0xbd70,0xbd72,0xbd76)); self.assertEqual(len(events),2)
            for denied, at in ((stack,0xbd70),(p.ADDR,0xbd76)):
                # In alias case denying target also blocks the earlier word store.
                if alias and at == 0xbd76: continue
                with self.assertRaises(m.Fault) as c: m.execute(self.writer,self.leaf,r,mem,deny_write=(denied,))
                f=c.exception; self.assertEqual(f.pc,at); self.assertEqual(f.events[-1][0],'write')
                if at == 0xbd70: self.assertEqual(f.mem,mem); self.assertEqual(f.regs[2],r[2]-16)
                else: self.assertEqual(f.mem[p.ADDR],mem[p.ADDR]); self.assertEqual(f.regs[15],0x2000bd72)
            with self.assertRaises(m.Fault) as c: m.execute(self.writer,self.leaf,r,mem,deny_read=(p.ADDR,))
            self.assertEqual(c.exception.pc,0xc35e); self.assertEqual(c.exception.mem[p.ADDR],0x82)

    def test_mutations(self):
        for which, index, mask in (('w',0,4),('w',2,4),('w',6,0x10),('w',9,0x08),('l',5,0x40),('l',8,1)):
            w=bytearray(self.writer); l=bytearray(self.leaf); (w if which=='w' else l)[index]^=mask
            with self.subTest(which=which,index=index):
                with self.assertRaises((AssertionError,m.Fault)): self.check(bytes(w),bytes(l),0x82,0xffffff00)

    def test_real_source_link(self):
        src = p.ROOT/'src/native/receive/record_actions.c'
        spec = json.loads((p.ROOT/p.SPEC).read_bytes())
        if p.sha((p.ROOT/p.SPEC).read_bytes()) != p.PINS[p.SPEC] or p.sha((p.ROOT/p.READER).read_bytes()) != p.PINS[p.READER]: raise RuntimeError('spec/reader identity')
        for tool in (p.CLANG,p.LD):
            if p.sha(tool.read_bytes()) != spec['tools'][tool.name]: raise RuntimeError('tool identity')
        ns={'__name__':'reader'}; exec(compile((p.ROOT/p.READER).read_bytes(),p.READER,'exec'),ns); ELF=ns['ELF']
        name='tsl9_record_dispatch_provider_bd6e'
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for lang in ('c','cpp'):
                obj=d/'source.o'; elf=d/'linked.elf'; script=d/'layout.ld'
                p.verify_stdint(p.CLANG,spec['flags'][lang],spec['stdint_sha256'],d)
                self.assertEqual(p.run([p.CLANG,*spec['flags'][lang],'-c',src,'-o',obj],d)['rc'],0)
                o=ELF(obj.read_bytes()); sym=[s for s in o.symbols if s['name']==name and s['section'] != 0]
                self.assertEqual(len(sym),1)
                sec=o.sections[sym[0]['section']]
                rel=[r for r in o.relocations if r['section']==sec['index']]
                self.assertEqual([(r['offset'],r['type'],o.symbols[r['symbol']]['name']) for r in rel],[(12,17,'tsl9_record_actions_provider_f058')])
                script.write_text('ENTRY('+name+')\ntsl9_record_actions_provider_f058 = 0xf058;\nSECTIONS { .writer 0xbd6e : { KEEP(*('+sec['name']+')) } }\n',encoding='ascii')
                self.assertEqual(p.run([p.LD,'--no-relax','--gc-sections','-T',script,'-o',elf,obj],d)['rc'],0)
                e=ELF(elf.read_bytes()); out=e.section('.writer'); syms=[s for s in e.symbols if s['name']==name and s['section']==out['index']]
                self.assertEqual((out['address'],len(syms),syms[0]['value'],syms[0]['size']),(m.START,1,m.START,16))
                self.assertEqual(e.data(out),self.writer+self.call)
                for value in range(256):
                    for high in (0, 0xffffff00, 0x80000000, 0x12345600):
                        for alias in (False, True): self.check(e.data(out)[:12],self.leaf,value,high,alias)

if __name__=='__main__': unittest.main()
