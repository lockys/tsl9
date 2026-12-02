#!/usr/bin/env python3
"""Host-compiled bounded C model versus the verified original BIN trace."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import nonzero_decode as n

HERE = Path(__file__).resolve().parent
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
# These are the registers read or written by this transcription, not a claim
# that it represents every architectural register.
MODELED = (0, 1, 3, 8, 10, 11, 12, 13, 15)
HARNESS = r'''
#include <stdio.h>
#include <stdint.h>
#include "model.c"
typedef struct { uint32_t a[64], v[64], count, events, addr, value; } Memory;
static int store(void *p, uint32_t addr, uint8_t value) {
    Memory *m = (Memory *)p; uint32_t i;
    if (addr >= 0x8000u && addr < 0x1ac00u) return -1;
    for (i=0; i<m->count; ++i) if (m->a[i] == addr) {
        m->v[i] = value; m->events++; m->addr=addr; m->value=value; return 0;
    }
    return -1;
}
int main(void) {
    uint32_t r[32], i; unsigned long x; Memory m = {0}; int result;
    for (i=0; i<32; ++i) { if (scanf("%lu", &x)!=1) return 2; r[i]=(uint32_t)x; }
    if (scanf("%lu", &x)!=1 || x>64) return 2; m.count=(uint32_t)x;
    for (i=0; i<m.count; ++i) {
        if (scanf("%lu", &x)!=1) return 2; m.a[i]=(uint32_t)x;
        if (scanf("%lu", &x)!=1) return 2; m.v[i]=(uint32_t)x;
    }
    result=nonzero_model(r, &m, store);
    printf("%d %u %u %u\n", result, m.events, m.addr, m.value);
    for (i=0; i<32; ++i) printf("%u%c", r[i], i==31?'\n':' ');
    for (i=0; i<m.count; ++i) printf("%u %u\n", m.a[i], m.v[i]);
    return 0;
}
'''


def checked(cmd, cwd, **kwargs):
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, timeout=60, **kwargs)


class NonzeroModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = n.BIN.read_bytes()
        n.verify(cls.raw)
        cls.temp = tempfile.TemporaryDirectory(prefix='nonzero-host-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.dir = Path(cls.temp.name)
        source = (HERE / 'nonzero_model.c').read_text()
        marker = 'r[15] = r[3] + 192u;'
        if source.count(marker) != 1:
            raise ValueError('mutant marker')
        (cls.dir / 'harness.c').write_text(HARNESS)
        cls.executables = {}
        for mutant in (False, True):
            (cls.dir / 'model.c').write_text(source.replace(marker, 'r[15] = r[3] + 193u;') if mutant else source)
            for lang in ('c', 'c++'):
                for opt in ('0', '2'):
                    exe = cls.dir / ('host-%s-%s-%s.exe' % (mutant, lang.replace('+', 'p'), opt))
                    if os.name == 'nt':
                        flags = '/TP /std:c++17' if lang == 'c++' else '/TC /std:c11'
                        msvc_opt = '/Od' if opt == '0' else '/O2'
                        cmd = 'call "%s" >nul && cl /nologo %s %s "%s" /Fe:"%s"' % (VCVARS, msvc_opt, flags, cls.dir / 'harness.c', exe)
                        batch = cls.dir / 'build.cmd'
                        batch.write_text('@echo off\n' + cmd + '\n')
                        checked(['cmd.exe', '/d', '/c', str(batch)], cls.dir)
                    else:
                        compiler = shutil.which('cc' if lang == 'c' else 'c++')
                        if not compiler:
                            raise RuntimeError('host compiler missing: ' + lang)
                        checked([compiler, '-x', lang, '-std=' + ('c11' if lang == 'c' else 'c++17'), '-O' + opt, str(cls.dir / 'harness.c'), '-o', str(exe)], cls.dir)
                    cls.executables[mutant, lang, opt] = exe

    def host(self, exe, r, memory):
        data = ' '.join(map(str, r)) + '\n' + str(len(memory)) + '\n'
        data += ''.join('%d %d\n' % item for item in memory.items())
        lines = checked([str(exe)], self.dir, input=data.encode()).stdout.splitlines()
        status, count, addr, value = map(int, lines[0].split())
        regs = list(map(int, lines[1].split()))
        mem = dict(tuple(map(int, line.split())) for line in lines[2:])
        events = [] if count == 0 else [(0x8218, 'write', addr, 1, value)]
        self.assertLessEqual(count, 1)
        return status, regs, mem, events

    def compare(self, exe, r, memory):
        trace = n.run(self.raw, r, memory.copy())
        status, regs, mem, events = self.host(exe, r, memory)
        self.assertEqual(status, 0)  # successful return denotes stop before 0x9124
        self.assertEqual(trace['pc'], 0x9124)
        self.assertEqual(mem, trace['memory'])
        self.assertEqual(events, trace['events'])
        self.assertEqual([regs[i] for i in MODELED], [trace['registers'][i] for i in MODELED])

    def test_differential(self):
        for gp in (0x6000, 0x3fec-193, 0xffffff80, 0xffffffff, 0xffffff3f):
            r = [(0x9e3779b9 * (i+1)) & n.MASK for i in range(32)]
            r[0], r[1], r[2], r[3], r[8], r[10] = 0, 0x10848, 0x4000, gp, 1, 1
            memory = {a: (a & 255) for a in range(0x3fe0, 0x4000)}
            memory[(gp+193) & n.MASK] = 0xab
            # Map the mutant's neighbouring target too, so the comparator sees
            # a successful but incorrect write rather than a callback failure.
            memory[(gp+194) & n.MASK] = 0xcd
            for mutant in (False, True):
                for lang in ('c', 'c++'):
                    for opt in ('0', '2'):
                        with self.subTest(gp=hex(gp), mutant=mutant, lang=lang, opt=opt):
                            exe = self.executables[mutant, lang, opt]
                            if mutant:
                                trace = n.run(self.raw, r, memory.copy())
                                status, _, actual_memory, events = self.host(exe, r, memory)
                                expected_addr = (gp + 193) & n.MASK
                                mutant_addr = (gp + 194) & n.MASK
                                self.assertEqual(status, 0)
                                self.assertEqual(trace['events'], [(0x8218, 'write', expected_addr, 1, 0)])
                                self.assertEqual(events, [(0x8218, 'write', mutant_addr, 1, 0)])
                                expected_memory = memory.copy()
                                expected_memory[expected_addr] = 0
                                self.assertEqual(trace['memory'], expected_memory)
                                mutant_memory = memory.copy()
                                mutant_memory[mutant_addr] = 0
                                self.assertEqual(actual_memory, mutant_memory)
                                self.assertNotEqual(actual_memory, trace['memory'])
                            else:
                                self.compare(exe, r, memory)

    def test_rejections(self):
        for addr in (0x6000, 0x8000, 0x1abff):
            r = [0]*32
            r[1], r[3], r[8], r[10] = 0x10848, (addr-193)&n.MASK, 1, 1
            memory = {0x4000: 9}
            with self.assertRaisesRegex(ValueError, 'unmapped RAM write'):
                n.run(self.raw, r, memory.copy())
            for lang in ('c', 'c++'):
                for opt in ('0', '2'):
                    status, _, result, events = self.host(self.executables[False, lang, opt], r, memory)
                    self.assertEqual((status, result, events), (-1, memory, []))
        rom_memory = {0x1abff: 17}
        with self.assertRaisesRegex(ValueError, 'RAM'):
            n.run(self.raw, r, rom_memory.copy())
        for lang in ('c', 'c++'):
            for opt in ('0', '2'):
                status, _, result, events = self.host(self.executables[False, lang, opt], r, rom_memory)
                self.assertEqual((status, result, events), (-1, rom_memory, []))
        r[10] = 0
        with self.assertRaisesRegex(ValueError, 'nonzero entry'):
            n.run(self.raw, r, memory.copy())
        for lang in ('c', 'c++'):
            for opt in ('0', '2'):
                status, _, result, events = self.host(self.executables[False, lang, opt], r, memory)
                self.assertEqual((status, result, events), (-1, memory, []))


if __name__ == '__main__':
    unittest.main()
