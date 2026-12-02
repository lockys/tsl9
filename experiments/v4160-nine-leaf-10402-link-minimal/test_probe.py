import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

import probe


class LinkedMutations(unittest.TestCase):
    def test_table_ranges(self):
        for size in (32, 40):
            self.assertTrue(probe.table_fits((1 << 32) - size, 1, size, 1 << 32))
            self.assertFalse(probe.table_fits((1 << 32) - size + 1, 1, size, (1 << 32) + size))
            self.assertFalse(probe.table_fits(100, 1, size, 100 + size - 1))

    def test_real_linked_elf(self):
        reference = bytes.fromhex('03d501058280')
        suffix = '.exe' if os.name == 'nt' else ''
        clang, ld = (str(probe.TOOLS / (n + suffix)) for n in ('clang', 'ld.lld'))
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            source, script = d / 'leaf.c', d / 'layout.ld'
            source.write_bytes(probe.extract())
            script.write_text('__global_pointer$ = 0x20004000;\ntsl9_witness_10402 = 0x20004050;\nPHDRS { leaf PT_LOAD FLAGS(5); }\nSECTIONS { .text.tsl9_state_leaf_entry_10402 0x10402 : { *(.text.tsl9_state_leaf_entry_10402) } :leaf }\n', encoding='ascii')
            for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
                obj, elf = d / (std + '.o'), d / (std + '.elf')
                for cmd in ([clang, '--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-Oz', '-fno-pic', '-msmall-data-limit=8', '-c', str(source), '-o', str(obj)],
                            [ld, '--relax', '--relax-gp', '-e', 'tsl9_state_leaf_entry_10402', '-T', str(script), '-o', str(elf), str(obj)]):
                    run = subprocess.run(cmd, capture_output=True, timeout=120)
                    self.assertEqual((run.returncode, run.stdout, run.stderr), (0, b'', b''), cmd)
                data = elf.read_bytes()
                probe.linked(data, reference)
                h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
                sections = [struct.unpack_from('<10I', data, h[6]+i*40) for i in range(h[12])]
                index = probe.linked(data, reference)['section_index']
                s = sections[index]
                ph = [struct.unpack_from('<8I', data, h[5]+i*32) for i in range(h[10])]
                load = next(i for i, p in enumerate(ph) if p[0] == 1 and p[2] <= s[3] < p[2]+p[5])
                # Reuse an existing non-load header, or add one into slack before the first section.
                spare = next((i for i, p in enumerate(ph) if p[0] != 1), None)
                if spare is None:
                    spare = len(ph)
                    mutable = bytearray(data)
                    struct.pack_into('<H', mutable, 44, h[10] + 1)
                    data = bytes(mutable)
                    ph.append((0,) * 8)
                alloc_spare = next(i for i, x in enumerate(sections) if i and i != index and not x[2] & 2 and x[1] not in (2, 3))
                lp, sp, sh = h[5]+load*32, h[5]+spare*32, h[6]+alloc_spare*40
                leaf = h[6]+index*40
                def check(label, changes, cause):
                    changed = bytearray(data)
                    for offset, value in changes:
                        struct.pack_into('<I', changed, offset, value)
                    with self.subTest(language=std, mutation=label):
                        with self.assertRaises(ValueError) as caught:
                            probe.linked(changed, reference)
                        self.assertEqual(str(caught.exception), cause)
                check('version', [(20, 0)], 'not RV32 little-endian ELF executable')
                check('ph bounds', [(28, len(data))], 'invalid program header table')
                check('ph entry size', [(42, 0)], 'invalid program header table')
                for flags in (0, 2, 4, 7, 14):
                    check('flags '+str(flags), [(leaf+8, flags)], 'leaf section type/flags/VMA/size mismatch')
                check('missing load', [(lp, 0)], 'leaf must intersect exactly one PT_LOAD')
                check('duplicate load', [(sp+i*4, v) for i, v in enumerate(ph[load])], 'leaf must intersect exactly one PT_LOAD')
                for pos in (s[3]-1, s[3]+5):
                    check('other vma '+str(pos), [(sp+i*4, v) for i, v in enumerate((1, 0, pos, 0, 0, 2, 4, 1))], 'leaf must intersect exactly one PT_LOAD')
                for pos in (s[4]-1, s[4]+5):
                    check('other file '+str(pos), [(sp+i*4, v) for i, v in enumerate((1, pos, 0x30000, 0, 2, 2, 4, 1))], f'PT_LOAD {spare} file overlap')
                check('VMA overflow', [(lp+8, 0xffffffff), (lp+20, 2)], f'PT_LOAD {load} VMA overflow')
                check('file overflow', [(lp+4, 0xffffffff), (lp+16, 2)], f'PT_LOAD {load} file overflow')
                check('file bounds', [(lp+4, len(data)), (lp+16, 1)], f'PT_LOAD {load} file bounds')
                check('filesz', [(lp+20, ph[load][4]-1)], f'PT_LOAD {load} filesz exceeds memsz')
                check('nonexec', [(lp+24, 4)], f'PT_LOAD {load} not executable')
                check('writable', [(lp+24, 7)], f'PT_LOAD {load} writable')
                check('execute only', [(lp+24, 1)], f'PT_LOAD {load} flags not RX')
                check('extra segment flag', [(lp+24, 13)], f'PT_LOAD {load} flags not RX')
                check('invalid align', [(lp+28, 3)], f'PT_LOAD {load} invalid alignment')
                check('other invalid align', [(sp+i*4, v) for i, v in enumerate((1, 0, 0x30000, 0, 0, 2, 4, 3))], f'PT_LOAD {spare} invalid alignment')
                check('other incongruent', [(sp+i*4, v) for i, v in enumerate((1, 1, 0x30000, 0, 0, 2, 4, 4))], f'PT_LOAD {spare} incongruent alignment')
                check('incongruent', [(lp+4, ph[load][1]+1)], f'PT_LOAD {load} incongruent alignment')
                check('target NOBITS', [(leaf+4, 8)], 'leaf section type/flags/VMA/size mismatch')
                check('target file overflow', [(leaf+16, 0xffffffff)], f'alloc section {index} file overflow')
                check('duplicate target', [(sh, s[0])], 'leaf section not unique')
                symtab = next(x for x in sections if x[1] == 2)
                strings = sections[symtab[6]]
                strdata = data[strings[4]:strings[4]+strings[5]]
                symbol = next(off for off in range(symtab[4], symtab[4]+symtab[5], 16)
                              if strdata[struct.unpack_from('<I', data, off)[0]:].startswith(b'tsl9_state_leaf_entry_10402\0'))
                changed = bytearray(data)
                changed[symbol+13] = 2
                with self.subTest(language=std, mutation='hidden symbol'):
                    with self.assertRaisesRegex(ValueError, '^leaf symbol identity mismatch$'):
                        probe.linked(changed, reference)
                check('partial VMA', [(lp+8, s[3]+1), (lp+16, 1), (lp+20, 1), (lp+28, 1)], f'PT_LOAD {load} partial VMA coverage')
                check('partial file', [(lp+4, s[4]+1), (lp+16, 1), (lp+28, 1)], f'PT_LOAD {load} partial file coverage')
                check('mapping', [(lp+4, ph[load][1]-1), (lp+16, ph[load][4]+1), (lp+20, ph[load][5]+1), (lp+28, 1)], f'PT_LOAD {load} mapping conflict')
                for pos in (s[3]-1, s[3]+5):
                    check('NOBITS '+str(pos), [(sh+4, 8), (sh+8, 2), (sh+12, pos), (sh+20, 2)], f'alloc section {alloc_spare} VMA overlap')
                for pos in (s[4]-1, s[4]+5):
                    check('alloc file '+str(pos), [(sh+4, 1), (sh+8, 2), (sh+12, 0), (sh+16, pos), (sh+20, 2)], f'alloc section {alloc_spare} file overlap')
                    check('nonalloc file '+str(pos), [(sh+4, 1), (sh+8, 0), (sh+16, pos), (sh+20, 2)], f'non-alloc section {alloc_spare} file overlap')
                check('alloc vma overflow', [(sh+8, 2), (sh+12, 0xffffffff), (sh+20, 2)], f'alloc section {alloc_spare} VMA overflow')
                check('alloc file overflow', [(sh+4, 1), (sh+8, 2), (sh+12, 0), (sh+16, 0xffffffff), (sh+20, 2)], f'alloc section {alloc_spare} file overflow')
                check('alloc file bounds', [(sh+4, 1), (sh+8, 2), (sh+12, 0), (sh+16, len(data)), (sh+20, 1)], f'alloc section {alloc_spare} file bounds')


if __name__ == '__main__':
    unittest.main()
