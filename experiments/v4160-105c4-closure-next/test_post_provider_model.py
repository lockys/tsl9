"""Compiled synthetic projection versus the identity-checked BIN decoder."""
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest

import entry9124_probe as entry
import post_provider_probe as oracle
from test_post_provider_probe import PostProvider, put

HERE = Path(__file__).resolve().parent
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
HARNESS = r'''
#include <stdio.h>
#include <stdint.h>
#include "model.c"
typedef struct { uint32_t a[512],v[512],n, count, ev[32][5]; } Mem;
static int access_mem(void *ctx, uint32_t pc, int write, uint32_t addr, unsigned width, uint32_t *v) {
    Mem *m=(Mem*)ctx; uint32_t i,j,ix[4],value=0;
    for(i=0;i<width;i++) {
        uint32_t a=addr+i;
        if(a>=0x8000u && a<0x1ac00u) return -1;
        for(j=0;j<m->n && m->a[j]!=a;j++) {}
        if(j==m->n) return -1;
        ix[i]=j;
        value |= m->v[j]<<(8*i);
    }
    if(write) { value=*v; for(i=0;i<width;i++) m->v[ix[i]]=(value>>(8*i))&255u; }
    else *v=value;
    if(m->count>=32) return -1;
    m->ev[m->count][0]=pc; m->ev[m->count][1]=(uint32_t)write;
    m->ev[m->count][2]=addr; m->ev[m->count][3]=width; m->ev[m->count][4]=value; m->count++;
    return 0;
}
int main(void) {
    uint32_t r[32],call,pc=0,target=0,i,j; unsigned long x; int status; Mem m={0};
    if(scanf("%lu",&x)!=1) return 2; call=(uint32_t)x;
    for(i=0;i<32;i++){if(scanf("%lu",&x)!=1)return 2;r[i]=(uint32_t)x;}
    if(scanf("%lu",&x)!=1 || x>512)return 2; m.n=(uint32_t)x;
    for(i=0;i<m.n;i++){if(scanf("%lu",&x)!=1)return 2;m.a[i]=(uint32_t)x;if(scanf("%lu",&x)!=1)return 2;m.v[i]=(uint32_t)x;}
    status=post_provider_model(call,r,&m,access_mem,&pc,&target);
    printf("%d %u %u %u\n",status,pc,target,m.count);
    for(i=0;i<32;i++)printf("%u%c",r[i],i==31?'\n':' ');
    for(i=0;i<m.n;i++)printf("%u %u\n",m.a[i],m.v[i]);
    for(i=0;i<m.count;i++){for(j=0;j<5;j++)printf("%u%c",m.ev[i][j],j==4?'\n':' ');}
    return 0;
}
'''


def checked(cmd, cwd, **kwargs):
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, timeout=90, **kwargs)


class Model(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = entry.image()
        cls.tmp = tempfile.TemporaryDirectory(prefix='post-provider-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.dir = Path(cls.tmp.name)
        source = (HERE / 'post_provider_model.c').read_text()
        marker = 'if (!r[8]) {'
        if source.count(marker) != 1:
            raise ValueError('mutant marker')
        (cls.dir / 'harness.c').write_text(HARNESS)
        cls.exes = {}
        for mutant in (False, True):
            (cls.dir / 'model.c').write_text(source.replace(marker, 'if (!(r[8] & 255u)) {') if mutant else source)
            for lang in ('c', 'c++'):
                for opt in ('0', '2'):
                    exe = cls.dir / ('m%d-%s-%s.exe' % (mutant, lang.replace('+','p'), opt))
                    if os.name == 'nt':
                        flags = '/TP /std:c++17' if lang == 'c++' else '/TC /std:c11'
                        cmd = 'call "%s" >nul && cl /nologo %s %s "%s" /Fe:"%s"' % (VCVARS, '/Od' if opt == '0' else '/O2', flags, cls.dir / 'harness.c', exe)
                        batch = cls.dir / 'build.cmd'; batch.write_text('@echo off\n' + cmd + '\n')
                        checked(['cmd.exe', '/d', '/c', str(batch)], cls.dir)
                    else:
                        cc = shutil.which('cc' if lang == 'c' else 'c++')
                        if not cc: raise RuntimeError('missing host compiler')
                        checked([cc, '-x', lang, '-std=' + ('c11' if lang == 'c' else 'c++17'), '-O'+opt, str(cls.dir/'harness.c'), '-o', str(exe)], cls.dir)
                    cls.exes[mutant, lang, opt] = exe

    def host(self, exe, call, r, memory):
        data = '%d\n' % call + ' '.join(map(str, r)) + '\n%d\n' % len(memory)
        data += ''.join('%d %d\n' % x for x in memory.items())
        lines = checked([str(exe)], self.dir, input=data.encode()).stdout.splitlines()
        status, pc, target, count = map(int, lines[0].split())
        regs = list(map(int, lines[1].split()))
        mem = dict(tuple(map(int, line.split())) for line in lines[2:2+len(memory)])
        events = []
        for line in lines[2+len(memory):]:
            p,w,a,n,v = map(int,line.split()); events.append((p, 'write' if w else 'read', a,n,v))
        self.assertEqual(count, len(events))
        return status, pc, target, regs, mem, events

    def compare(self, exe, call, r, memory):
        expected = oracle.run(self.raw, call, r, memory)
        status, pc, target, regs, mem, events = self.host(exe, call, r, memory)
        self.assertEqual(status, 0)
        self.assertEqual((pc,target), (expected['pc'],expected['target']), 'stop/target')
        self.assertEqual(regs, expected['registers'], 'registers')
        self.assertEqual(mem, expected['memory'], 'RAM')
        self.assertEqual(events, expected['events'], 'events')

    def test_differential(self):
        f = PostProvider(); rng = random.Random(419)
        cases = []
        for s0 in (0,1,256,0xffffffff):
            r,m=f.state(); r[8]=s0; cases.append((0x91b4,r,m))
        for a0 in (0,1,0xffffffff):
            r,m=f.state(); r[10]=a0; cases.append((0x922e,r,m))
        r,m=f.state(); r[8]=256; r[3]=0x20003018-166; r[2]=0x20003004
        for i in range(32): m.setdefault(r[2]+i,0)
        m[0x20003018]=0x55; cases.append((0x91b4,r,m))
        r,m=f.state(); r[2]=0xfffffff0
        for i in range(32): m[(r[2]+i)&0xffffffff]=rng.randrange(256)
        cases.append((0x922e,r,m))
        r,m=f.state(); r[3]=0xffffff80; m[(r[3]+166)&0xffffffff]=33
        r[9]=0; r[18]=0xfffffff8
        for i in range(12): m[(r[18]+i)&0xffffffff]=rng.randrange(256)
        cases.append((0x91b4,r,m))
        for call,r,m in cases:
            for lang in ('c','c++'):
                for opt in ('0','2'):
                    with self.subTest(call=hex(call),s0=r[8],lang=lang,opt=opt):
                        self.compare(self.exes[False,lang,opt],call,r,m)

    def test_s1_shift_and_s3_multiply_boundaries(self):
        # Keep the resulting slot fixed, even when 12*s1 and s2 addition wrap.
        slot = 0x20003018
        shifts = {15: 0x8000, 16: 0, 31: 0, 32: 1, 33: 2, 0xffffffff: 0}
        products = {0: (0, 0), 4294967: (4294967000, 6871947),
                    4294968: (704, 1), 0xffffffff: (4294966296, 6871946)}
        for s1, low16 in shifts.items():
            for s3, (product, quotient) in products.items():
                for s0 in (0, 256):
                    r, m = PostProvider().state()
                    r[9], r[19], r[8] = s1, s3, s0
                    r[18] = (slot - 12 * s1) & 0xffffffff
                    result = oracle.run(self.raw, 0x91b4, r, m)
                    steps = {pc: after for pc, _, _, after in result['trace']}
                    with self.subTest(s1=s1, s3=s3, s0=s0):
                        self.assertEqual(steps[0x91b8][15], (12 * s1) & 0xffffffff)
                        self.assertEqual(steps[0x91c2][11], 1 << (s1 & 31))
                        self.assertEqual(steps[0x91c6][15], slot)
                        self.assertEqual(steps[0x91de][11], low16)
                        self.assertEqual(steps[0x91d4][12], product)
                        self.assertEqual(steps[0x91e0][12], quotient)
                        self.assertEqual(result['events'][1:3], [
                            (0x91c8, 'write', slot, 1, s0 & 255),
                            (0x91cc, 'write', slot + 8, 4, r[20])])
                        self.assertEqual((result['registers'][11], result['registers'][12]),
                                         (low16, quotient))
                    for lang in ('c', 'c++'):
                        for opt in ('0', '2'):
                            with self.subTest(s1=s1, s3=s3, s0=s0, lang=lang, opt=opt):
                                self.compare(self.exes[False, lang, opt], 0x91b4, r, m)

    def test_mutant_rejected_by_same_oracle(self):
        r,m=PostProvider().state(); r[8]=256
        for lang in ('c','c++'):
            for opt in ('0','2'):
                with self.subTest(lang=lang,opt=opt):
                    with self.assertRaisesRegex(AssertionError, 'stop/target'):
                        self.compare(self.exes[True,lang,opt],0x91b4,r,m)

    def test_unmapped_and_unaligned_fail(self):
        for addr in (0x20001001,0x60000000):
            r,m=PostProvider().state(); r[2]=addr
            with self.assertRaises(ValueError): oracle.run(self.raw,0x922e,r,m)
            for lang in ('c','c++'):
                for opt in ('0','2'):
                    self.assertEqual(self.host(self.exes[False,lang,opt],0x922e,r,m)[0],-1)

if __name__ == '__main__': unittest.main()
