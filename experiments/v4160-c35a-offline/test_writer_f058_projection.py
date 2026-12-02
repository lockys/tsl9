import hashlib
import json
import tempfile
import unittest
from pathlib import Path
import probe as p
import writer_f058_projection as m

class Projection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=(p.ROOT/p.BIN).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=p.PINS[p.BIN]: raise RuntimeError('BIN SHA')
        cls.code={pc:raw[pc-0x8000:pc-0x8000+len(bytes.fromhex(h))] for pc,h in m.CODE.items()}
        if any(cls.code[pc]!=bytes.fromhex(h) for pc,h in m.CODE.items()): raise RuntimeError('wrong instruction bytes')
        if p.jal(cls.code[0xbd7a],0xbd7a)!=0xf058: raise RuntimeError('JAL target')

    def setup_case(self, value, top, alias=False):
        r=[(0x87654321 ^ (i*0x1020304)) & m.MASK for i in range(32)]
        r[0]=0; r[1]=0x12345679; r[2]=0x80001000; r[3]=0x20001000; r[10]=value
        slot=r[2]-4; gp=r[3]+84; ptr=0x20002000
        if alias: ptr=p.ADDR-3
        mem={a:0x71 for a in range(slot-16,slot+4)}
        mem.update({p.ADDR:0x99})
        for i in range(4): mem[gp+i]=(ptr>>(8*i))&255
        mem[ptr+3]=(top<<6)|0x25
        return r,mem

    def oracle(self,r,mem):
        r=r.copy(); mem=mem.copy(); ev=[]
        def write(pc,addr,n,v):
            ev.append(('write',pc,addr,n,v & ((1<<(8*n))-1)))
            for i in range(n): mem[addr+i]=(v>>(8*i))&255
        r[2]-=16; write(0xbd70,r[2]+12,4,r[1]); r[15]=0x2000bd72
        write(0xbd76,p.ADDR,1,r[10]); r[1]=0xbd7e
        trace=[0xbd6e,0xbd70,0xbd72,0xbd76,0xbd7a,0xf058]
        if r[10]==0:
            r[2]-=16; r[10]=0xedf2; write(0xf096,r[2]+12,4,r[1])
            trace += [0xf08c,0xf08e,0xf092,0xf096]
            return 0xf098,tuple(r),mem,tuple(ev),tuple(trace)
        r[15]=(r[3]+84)&m.MASK; ev.append(('read',0xf05e,r[15],4))
        r[15]=sum(mem[(r[15]+i)&m.MASK]<<(8*i) for i in range(4))
        r[14]=1; r[12]=25; ev.append(('read',0xf064,(r[15]+3)&m.MASK,1))
        r[15]=mem[(r[15]+3)&m.MASK]>>6
        trace += [0xf05a,0xf05e,0xf060,0xf062,0xf064,0xf068,0xf06a]
        if r[15]!=1:
            r[14]=3; r[12]=40; trace += [0xf06e,0xf070,0xf074]
            if r[15]!=3: r[12]=32; trace += [0xf078]
        r[13]=0; r[11]=1; r[10]=0xedf2
        trace += [0xf07c,0xf07e,0xf080,0xf084]
        return 0xf088,tuple(r),mem,tuple(ev),tuple(trace)

    def fault_oracle(self, initial, memory, deny_read=(), deny_write=()):
        # Independent, straight-line architectural specification, including failed accesses.
        r=initial.copy(); r[0]=0; mem=memory.copy(); events=[]; trace=[]
        def step(pc): trace.append(pc)
        def access(pc,kind,addr,size,value=0):
            addr &= 0xffffffff
            event=(kind,pc,addr,size,value & ((1<<(size*8))-1)) if kind=='write' else (kind,pc,addr,size)
            events.append(event)
            addresses=[(addr+i)&0xffffffff for i in range(size)]
            denied=deny_write if kind=='write' else deny_read
            if any(a not in mem or a in denied for a in addresses):
                raise m.Fault(kind,pc,r,mem,events,trace)
            if kind=='write':
                for i,a in enumerate(addresses): mem[a]=(value>>(8*i))&255
            else: return sum(mem[a]<<(i*8) for i,a in enumerate(addresses))
        step(0xbd6e); r[2]=(r[2]-16)&0xffffffff
        step(0xbd70); access(0xbd70,'write',r[2]+12,4,r[1])
        step(0xbd72); r[15]=0x2000bd72
        step(0xbd76); access(0xbd76,'write',0x2000bf12,1,r[10])
        step(0xbd7a); r[1]=0xbd7e
        step(0xf058)
        if r[10]==0:
            step(0xf08c); r[2]=(r[2]-16)&0xffffffff
            step(0xf08e); r[10]=0xf08e
            step(0xf092); r[10]=0xedf2
            step(0xf096); access(0xf096,'write',r[2]+12,4,r[1])
            return
        step(0xf05a); r[15]=(r[3]+84)&0xffffffff
        step(0xf05e); r[15]=access(0xf05e,'read',r[15],4)
        step(0xf060); r[14]=1
        step(0xf062); r[12]=25
        step(0xf064); r[15]=access(0xf064,'read',r[15]+3,1)
        step(0xf068); r[15] >>= 6
        step(0xf06a)
        if r[15]!=1:
            step(0xf06e); r[14]=3
            step(0xf070); r[12]=40
            step(0xf074)
            if r[15]!=3: step(0xf078); r[12]=32
        step(0xf07c); r[13]=0
        step(0xf07e); r[11]=1
        step(0xf080); r[10]=0xf080
        step(0xf084); r[10]=0xedf2

    def check_fault(self,r,mem,**kw):
        with self.assertRaises(m.Fault) as expected: self.fault_oracle(r,mem,**kw)
        with self.assertRaises(m.Fault) as actual: m.execute(self.code,r,mem,**kw)
        a=actual.exception; e=expected.exception
        self.assertEqual((str(a),a.pc,a.regs,a.mem,a.events,a.trace),
                         (str(e),e.pc,e.regs,e.mem,e.events,e.trace))

    def test_values_and_alias(self):
        for high in (0,0x100,0x80000000,0xffffff00,0x12345600):
            for low in range(256):
                for top in range(4):
                    for alias in (False,True):
                        r,mem=self.setup_case(high|low,top,alias)
                        self.assertEqual(m.execute(self.code,r,mem),self.oracle(r,mem))

    def test_stack_pointer_alias(self):
        r,mem=self.setup_case(0x100,0)
        # The earlier RA store supplies the subsequent GP-relative pointer.
        r[3]=r[2]-4-84
        mem[r[1]+3]=0xc0
        self.assertEqual(m.execute(self.code,r,mem),self.oracle(r,mem))
        self.check_fault(r,mem,deny_read=(r[2]-4,))

    def test_faults(self):
        r,mem=self.setup_case(0x100,2)
        result=m.execute(self.code,r,mem)
        for event in result[3]:
            kind,pc,addr,size=event[:4]
            for i in range(size):
                kw={'deny_'+kind:(addr+i,)}
                self.check_fault(r,mem,**kw)
        r,mem=self.setup_case(0,0)
        for event in m.execute(self.code,r,mem)[3]:
            for i in range(event[3]):
                self.check_fault(r,mem,deny_write=(event[2]+i,))
        r,mem=self.setup_case(1,0,True)
        self.check_fault(r,mem,deny_read=(p.ADDR,))
        del mem[r[3]+84]
        self.check_fault(r,mem)
        # Missing bytes may cause an earlier write/read fault under aliasing.
        for value,alias in ((0,False),(0x100,False),(1,True)):
            r,mem=self.setup_case(value,2,alias)
            for event in m.execute(self.code,r,mem)[3]:
                for i in range(event[3]):
                    missing=mem.copy(); del missing[(event[2]+i)&m.MASK]
                    self.check_fault(r,missing)

    def test_jal_decoding(self):
        def decode(raw,pc):
            w=int.from_bytes(raw,'little')
            self.assertEqual(w & 127,0x6f)
            rd=(w>>7)&31
            imm=((w>>31)&1)*1048576 + ((w>>12)&255)*4096 + ((w>>20)&1)*2048 + ((w>>21)&1023)*2
            if imm & 0x100000: imm-=0x200000
            return rd,(pc+imm)&0xffffffff
        for pc,rd,target in ((0xbd7a,1,0xf058),(0xf088,0,0x9124),(0xf098,1,0x90b0)):
            self.assertEqual(decode(self.code[pc],pc),(rd,target))

    def test_semantic_mutants(self):
        for mutant,value,top in (('condition',0x100,0),('immediate',1,1),('register',1,1)):
            r,mem=self.setup_case(value,top)
            with self.subTest(mutant=mutant):
                self.assertNotEqual(m.execute(self.code,r,mem,_mutant=mutant),self.oracle(r,mem))
        r,mem=self.setup_case(0,0)
        deny=(r[2]-20+3,)
        with self.assertRaises(m.Fault) as expected: self.fault_oracle(r,mem,deny_write=deny)
        with self.assertRaises(m.Fault) as altered: m.execute(self.code,r,mem,deny_write=deny,_mutant='fault_order')
        self.assertNotEqual(altered.exception.events,expected.exception.events)
        self.assertEqual(altered.exception.mem,expected.exception.mem)

    def test_real_entry_source(self):
        path='src/native/receive/record_helpers.c'
        source=(p.ROOT/path).read_bytes()
        build=json.loads((p.ROOT/'src/source-build-manifest.json').read_bytes())
        manifest=json.loads((p.ROOT/'src/source-manifest.json').read_bytes())
        specraw=(p.ROOT/p.SPEC).read_bytes(); reader=(p.ROOT/p.READER).read_bytes()
        if p.sha(specraw)!=p.PINS[p.SPEC] or p.sha(reader)!=p.PINS[p.READER]: raise RuntimeError('spec/reader identity')
        spec=json.loads(specraw)
        for data in (build,manifest):
            files=[x for x in data['files'] if x.get('destination')==path]
            units=[x for x in data['native_units'] if x.get('curated_unit')==path]
            self.assertEqual(len(files),1); self.assertEqual(len(units),1)
            self.assertEqual(files[0]['sha256'],p.sha(source))
            self.assertEqual(units[0]['profile'],spec['profile'])
        self.assertEqual(build['code_profiles'][spec['profile']],spec['flags'])
        for tool in (p.CLANG,p.LD): self.assertEqual(p.sha(tool.read_bytes()),spec['tools'][tool.name])
        ns={'__name__':'reader'}; exec(compile(reader,p.READER,'exec'),ns); ELF=ns['ELF']
        name='tsl9_record_actions_provider_f058'
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for lang in ('c','cpp'):
                p.verify_stdint(p.CLANG,spec['flags'][lang],spec['stdint_sha256'],d)
                obj=d/'entry.o'; elf=d/'entry.elf'; script=d/'layout.ld'
                self.assertEqual(p.run([p.CLANG,*spec['flags'][lang],'-c',p.ROOT/path,'-o',obj],d)['rc'],0)
                o=ELF(obj.read_bytes()); syms=[s for s in o.symbols if s['name']==name and s['section']!=0]
                self.assertEqual(len(syms),1); sec=o.sections[syms[0]['section']]
                rel=[r for r in o.relocations if r['section']==sec['index']]
                self.assertEqual([(x['offset'],x['type'],o.symbols[x['symbol']]['name']) for x in rel],[(0,44,'tsl9_record_helpers_block_f08c')])
                script.write_text('ENTRY('+name+')\ntsl9_record_helpers_block_f08c = 0xf08c;\nSECTIONS { .entry 0xf058 : { KEEP(*('+sec['name']+')) } }\n',encoding='ascii')
                self.assertEqual(p.run([p.LD,'--no-relax','--gc-sections','-T',script,'-o',elf,obj],d)['rc'],0)
                e=ELF(elf.read_bytes()); out=e.section('.entry')
                self.assertEqual(out['address'],0xf058); self.assertEqual(e.data(out),self.code[0xf058])

    def test_mutations(self):
        for value in (0,1,0x100):
            for top in range(4):
                r,mem=self.setup_case(value,top)
                result=m.execute(self.code,r,mem)
                for pc in result[4]+(result[0],):
                    bad=self.code.copy(); b=bytearray(bad[pc]); b[0]^=1; bad[pc]=bytes(b)
                    with self.assertRaises(m.Fault): m.execute(bad,r,mem)
        self.assertNotEqual(hashlib.sha256(b'wrong').hexdigest(),p.PINS[p.BIN])

if __name__=='__main__': unittest.main()
