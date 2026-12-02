"""Host-compiled differential tests of the bounded synthetic model."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import reference_40068 as ref
import reference_deallocate_tail as oracle

HERE = Path(__file__).resolve().parent
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
NAMES = ('zero','ra','sp','gp','tp','t0','t1','t2','s0','s1','a0','a1','a2','a3','a4','a5','a6','a7','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','t3','t4','t5','t6')
HARNESS = r'''
#include <stdio.h>
#include <stdint.h>
#include "model.c"
typedef struct { uint32_t a[256], b[256], n, count, ev[32][4]; } Mem;
static int mem(void *ctx, int op, uint32_t a, unsigned width, uint32_t *v) {
    Mem *m=(Mem*)ctx; uint32_t ix[4], i,j,x=0;
    if(op!=2) {
        for(i=0;i<width;i++) {
            for(j=0;j<m->n && m->a[j]!=(uint32_t)(a+i);j++) {}
            if(j==m->n) return -1;
            ix[i]=j; x |= m->b[j] << (8*i);
        }
        if(op==1) { x=*v; for(i=0;i<width;i++) m->b[ix[i]]=(x>>(8*i))&255u; }
        else *v=x;
    }
    m->ev[m->count][0]=(uint32_t)op; m->ev[m->count][1]=a;
    m->ev[m->count][2]=width; m->ev[m->count][3]=x; m->count++;
    return 0;
}
int main(void) {
    Mem m={0}; uint32_t r[32],stop=0,i,j; unsigned long x; int status;
    for(i=0;i<32;i++){if(scanf("%lu",&x)!=1)return 2;r[i]=(uint32_t)x;}
    if(scanf("%lu",&x)!=1 || x>256)return 2; m.n=(uint32_t)x;
    for(i=0;i<m.n;i++){if(scanf("%lu",&x)!=1)return 2;m.a[i]=(uint32_t)x;if(scanf("%lu",&x)!=1)return 2;m.b[i]=(uint32_t)x;}
    status=reference_deallocate_model(r,&m,mem,&stop);
    printf("%d %u %u\n",status,stop,m.count);
    for(i=0;i<32;i++)printf("%u%c",r[i],i==31?'\n':' ');
    for(i=0;i<m.n;i++)printf("%u %u\n",m.a[i],m.b[i]);
    for(i=0;i<m.count;i++)for(j=0;j<4;j++)printf("%u%c",m.ev[i][j],j==3?'\n':' ');
    return 0;
}
'''

def checked(cmd, cwd, **kw):
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, timeout=90, **kw)

class Differential(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = ref.CARRIER.read_bytes()
        cls.tmp = tempfile.TemporaryDirectory(prefix='deallocate-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.dir = Path(cls.tmp.name)
        source = (HERE/'reference_deallocate_model.c').read_text()
        marker = 'if (r[14] == r[15])'
        if source.count(marker) != 1: raise ValueError('mutant marker')
        (cls.dir/'harness.c').write_text(HARNESS)
        cls.exes = {}
        for mutant in (False, True):
            (cls.dir/'model.c').write_text(source.replace(marker, 'if (r[14] != r[15])') if mutant else source)
            for lang in ('c','c++'):
                for opt in ('0','2'):
                    exe = cls.dir/('m%d-%s-%s.exe' % (mutant,lang.replace('+','p'),opt))
                    if os.name == 'nt':
                        flags = '/TP /std:c++17' if lang == 'c++' else '/TC /std:c11'
                        cmd = 'call "%s" >nul && cl /nologo %s %s "%s" /Fe:"%s"' % (VCVARS, '/Od' if opt == '0' else '/O2', flags, cls.dir/'harness.c', exe)
                        batch=cls.dir/'build.cmd'; batch.write_text('@echo off\n'+cmd+'\n')
                        checked(['cmd.exe','/d','/c',str(batch)],cls.dir)
                    else:
                        cc=shutil.which('cc' if lang=='c' else 'c++')
                        if not cc: raise RuntimeError('missing host compiler')
                        checked([cc,'-x',lang,'-std='+('c11' if lang=='c' else 'c++17'),'-O'+opt,str(cls.dir/'harness.c'),'-o',str(exe)],cls.dir)
                    cls.exes[mutant,lang,opt]=exe

    def host(self, exe, r, m):
        data=' '.join(str(r[n]) for n in NAMES)+'\n%d\n'%len(m)+''.join('%d %d\n'%x for x in m.items())
        lines=checked([str(exe)],self.dir,input=data.encode()).stdout.splitlines()
        status,stop,count=map(int,lines[0].split())
        regs=dict(zip(NAMES,map(int,lines[1].split())))
        memory=dict(tuple(map(int,x.split())) for x in lines[2:2+len(m)])
        events=[]
        for line in lines[2+len(m):]:
            op,a,n,v=map(int,line.split())
            events.append(('fence.i',) if op==2 else ('store' if op==1 else 'load',a,n,v))
        self.assertEqual(count,len(events))
        return status,stop,regs,memory,events

    def compare(self, exe, r, m):
        expected=oracle.execute(self.raw,r,m)
        status,stop,regs,memory,events=self.host(exe,r,m)
        self.assertEqual(status,0)
        self.assertEqual((regs,memory,events,stop),expected,'differential mismatch')

    def cases(self):
        mask=0xffffffff; mmio=0x4002420c
        cases=[]
        for sp in (0x20001000, mmio+8, mmio+12, mmio+4, 6):
            for a0 in (0,0x20002002,0x20003002,mmio+2,1):
                r={n:(0x10203040+i*0x10101)&mask for i,n in enumerate(NAMES)}
                r.update(zero=0,sp=sp,a0=a0,s0=0x12345678,s1=0x87654321,ra=0xabcdef01)
                m={}
                for i in range(-16,4): m[(sp+i)&mask]=(i*7)&255
                for i in range(4): m[mmio+i]=[0x11,0x22,0x33,0x44][i]
                if a0: m[(a0-2)&mask]=0xff if a0==0x20003002 else 0x42
                cases.append((r,m))
        return cases

    def test_differential(self):
        for i,(r,m) in enumerate(self.cases()):
            for lang in ('c','c++'):
                for opt in ('0','2'):
                    with self.subTest(case=i,lang=lang,opt=opt): self.compare(self.exes[False,lang,opt],r,m)

    def test_marker_alias_observes_cleared_byte(self):
        r,m=self.cases()[3]
        regs, memory, events, stop = oracle.execute(self.raw,r,m)
        self.assertIn(('load',0x4002420c,1,0),events)
        self.assertEqual((regs['a4'],regs['a0'],stop),(0,4,0x431e2))
        for lang in ('c','c++'):
            for opt in ('0','2'):
                self.compare(self.exes[False,lang,opt],r,m)

    def test_mutant_rejected(self):
        r,m=self.cases()[1]
        for lang in ('c','c++'):
            for opt in ('0','2'):
                with self.subTest(lang=lang,opt=opt):
                    with self.assertRaisesRegex(AssertionError,'differential mismatch'):
                        self.compare(self.exes[True,lang,opt],r,m)

    def test_missing_mapping(self):
        # Explicit instruction-boundary expectations, not the raising Python oracle.
        # Each stage names the failing operation; no failed access emits an event.
        mmio, mask = 0x4002420c, 0xffffffff
        fixtures = []
        for sp in (0x20001000, 6, mmio+8, mmio+12, mmio+4):
            r = {n:(0x10203040+i*0x10101)&mask for i,n in enumerate(NAMES)}
            r.update(zero=0,sp=sp,a0=0x20002002,s0=0x12345678,
                     s1=0x87654321,ra=0xabcdef01)
            m = {(sp-16+i)&mask:(i*7)&255 for i in range(20)}
            m.update({mmio+i:b for i,b in enumerate((0x11,0x22,0x33,0x44))})
            m[0x20002000] = 0x42
            saved = (sp-16)&mask
            s0addr, s1addr, raaddr = ((saved+8)&mask, (saved+4)&mask, (saved+12)&mask)
            first = ('store',s0addr,4,0x12345678)
            second = ('store',s1addr,4,0x87654321)
            third = ('store',raaddr,4,0xabcdef01)
            # A missing MMIO byte may instead fail an aliased earlier save.
            for stage, addr, completed, changed_s0 in (
                    ('save-s0',s0addr,[],False),
                    ('save-s1',s1addr,[first],False),
                    ('save-ra',raaddr,[first,second],True)):
                for byte in range(4):
                    fixtures.append((sp,stage,addr+byte & mask,r,m,completed,changed_s0,None))
            if sp == 0x20001000:
                for byte in range(4):
                    fixtures.append((sp,'mmio-load',mmio+byte,r,m,
                                     [first,second,third],True,None))
            # Successful prefix with shared stack/MMIO bytes. Exact loaded values
            # depend on which saved word aliases MMIO, not on the Python oracle.
            loaded = {mmio+8:0x12345678, mmio+12:0x87654321,
                      mmio+4:0xabcdef01}.get(sp,0x44332211)
            completed = [first,second,third,('load',mmio,4,loaded),
                         ('store',mmio,4,0),('fence.i',)]
            fixtures.append((sp,'marker',0x20002000,r,m,completed,True,loaded))

        for sp,stage,missing,r,m,events,changed_s0,loaded in fixtures:
            memory = m.copy()
            del memory[missing]
            expected_memory = memory.copy()
            for event in events:
                if event[0] == 'store':
                    _,addr,width,value = event
                    for i in range(width):
                        expected_memory[(addr+i)&mask] = (value >> (8*i))&255
            regs = r.copy()
            regs['sp'] = (sp-16)&mask
            if changed_s0: regs['s0'] = 0x40024000
            if loaded is not None: regs['s1'] = loaded
            for lang in ('c','c++'):
                for opt in ('0','2'):
                    with self.subTest(sp=hex(sp),stage=stage,missing=hex(missing),lang=lang,opt=opt):
                        status,stop,actual_regs,actual_memory,actual_events = self.host(
                            self.exes[False,lang,opt],r,memory)
                        self.assertEqual(status,-1)
                        # stop is unspecified on failure; all observable state is checked.
                        self.assertEqual(actual_regs,regs,'all registers at failure')
                        self.assertEqual(actual_memory,expected_memory,'atomic memory at failure')
                        self.assertEqual(actual_events,events,'completed ordered events')

if __name__=='__main__': unittest.main()
