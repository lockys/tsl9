#!/usr/bin/env python3
import json
import struct
import subprocess
import sys
import unittest
import proof

class Tests(unittest.TestCase):
    def test_objects_and_mutations(self):
        results = []
        for filename, pin in proof.PINS.items():
            raw = (proof.BASE/filename).read_bytes(); proof.pinned(raw,pin)
            results.append(proof.observe(raw))
            h = struct.unpack_from('<16sHHIIIIIHHHHHH',raw)
            so = h[6]; ss = [struct.unpack_from('<10I',raw,so+40*i) for i in range(h[12])]
            shstr = ss[h[13]]; names = raw[shstr[4]:shstr[4]+shstr[5]]
            def section(n):
                return next(i for i,s in enumerate(ss) if names[s[0]:names.find(b'\0',s[0])].decode() == n)
            leaf = section(proof.SEC); rela = section('.rela'+proof.SEC); sym = section('.symtab')
            rs = ss[rela]; sy = ss[sym]; st = ss[sy[6]]; strings = raw[st[4]:st[4]+st[5]]
            def symbol(n):
                for i in range(sy[5]//16):
                    x = struct.unpack_from('<I',raw,sy[4]+16*i)[0]
                    if strings[x:strings.find(b'\0',x)].decode() == n: return i
                raise RuntimeError(n)
            witness = symbol('tsl9_witness_10408'); function = symbol('tsl9_state_leaf_entry_10408')
            def mutate(offset, fmt, value, error):
                data = bytearray(raw); struct.pack_into(fmt,data,offset,value)
                with self.assertRaisesRegex(ValueError, '^'+error+'$'): proof.observe(data)
                with self.assertRaisesRegex(ValueError, '^pinned input bytes mismatch$'): proof.pinned(data,pin)
            for offset, fmt, value in [(0,'B',0), (4,'B',2), (5,'B',2), (6,'B',0), (18,'<H',0), (20,'<I',0)]:
                mutate(offset,fmt,value,'ELF32 RISC-V ET_REL')
            mutate(32,'<I',0xffffffff,'section table')
            mutate(so+40*leaf+16,'<I',0xffffffff,'section bounds')
            for truncated, error in [(raw[:51], 'header bounds'), (raw[:so+40*h[12]-1], 'section table')]:
                with self.assertRaisesRegex(ValueError, '^'+error+'$'): proof.observe(truncated)
                with self.assertRaisesRegex(ValueError, '^pinned input bytes mismatch$'): proof.pinned(truncated,pin)
            extra = next(i for i,s in enumerate(ss) if s[1] == 1 and i != leaf)
            for typ in (2,11):
                mutate(so+40*extra+4,'<I',typ,'symbol table types/count')
            mutate(so+40*sym+4,'<I',1,'symbol table types/count')
            mutate(so+40*sym,'<I',ss[extra][0],'section identity .symtab')
            mutate(so+40*extra,'<I',ss[sym][0],'section identity .symtab')
            mutate(rs[4]+12,'<12s',raw[rs[4]:rs[4]+12],'leaf relocations mismatch')
            other_rela = next(i for i,s in enumerate(ss) if s[1] == 4 and i != rela and s[7] != leaf)
            mutate(so+40*other_rela+28,'<I',leaf,'unexpected leaf relocation section')
            # No native REL is assumed: change only the nonleaf type to form a valid baseline,
            # then change only its owner; the baseline must pass the same observation.
            rel_baseline = bytearray(raw)
            struct.pack_into('<I',rel_baseline,so+40*other_rela+4,9)
            self.assertEqual(proof.observe(rel_baseline),results[-1])
            struct.pack_into('<I',rel_baseline,so+40*other_rela+28,leaf)
            with self.assertRaisesRegex(ValueError, '^unexpected leaf relocation section$'): proof.observe(rel_baseline)
            with self.assertRaisesRegex(ValueError, '^pinned input bytes mismatch$'): proof.pinned(rel_baseline,pin)
            mutate(rs[4]+4,'<I', 26, 'leaf relocations mismatch')
            mutate(rs[4],'<I', 2, 'leaf relocations mismatch')
            mutate(rs[4]+8,'<i', 1, 'leaf relocations mismatch')
            mutate(rs[4]+4,'<I', witness<<8|27, 'leaf relocations mismatch')
            mutate(rs[4]+12+4,'<I', witness<<8|51, 'leaf relocations mismatch')
            mutate(rs[4]+24+4,'<I', witness<<8|26, 'leaf relocations mismatch')
            mutate(so+40*rela+28,'<I', 1, 'relocation section owner/link mismatch')
            mutate(so+40*rela+24,'<I', 1, 'relocation section owner/link mismatch')
            mutate(sy[4]+4,'<I', 1, 'null symbol mismatch')
            mutate(sy[4]+16*witness+13,'B',0,'symbol attributes tsl9_witness_10408')
            mutate(sy[4]+16*witness+14,'<H',leaf,'symbol attributes tsl9_witness_10408')
            mutate(sy[4]+16*function+14,'<H',0xfff1,'symbol attributes tsl9_state_leaf_entry_10408')
            # Rename a real symbol by its string-table offset, producing a duplicate identity.
            nameoff = struct.unpack_from('<I',raw,sy[4]+16*witness)[0]
            mutate(sy[4]+16*function,'<I',nameoff,'symbol identity tsl9_state_leaf_entry_10408')
            other = next(i for i in range(1,sy[5]//16) if i not in (witness,function))
            mutate(sy[4]+16*other,'<I',nameoff,'symbol identity tsl9_witness_10408')
            mutate(ss[leaf][4],'B',0,'leaf bytes mismatch')
        self.assertTrue(all(r == results[0] for r in results))
    def test_cli_fail_closed(self):
        p = subprocess.run([sys.executable,*(['-O'] if sys.flags.optimize else []),'-B',str(proof.Path(proof.__file__))],capture_output=True,text=True)
        self.assertEqual(p.returncode,1); report=json.loads(p.stdout)
        self.assertFalse(report['passed']); self.assertTrue(report['bounded_checks_passed']); self.assertEqual(report['python_optimize'],sys.flags.optimize)

if __name__ == '__main__': unittest.main()
