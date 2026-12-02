import os
from pathlib import Path
import struct
import tempfile
import unittest

import probe


class RealObjects(unittest.TestCase):
    def test_mutations(self):
        _, leaf = probe.extract()
        clang = probe.TOOLS / ('clang.exe' if os.name == 'nt' else 'clang')
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp); source = d/'leaf.c'; source.write_bytes(leaf)
            for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
                out = d/(std+'.o'); probe.compile_one(clang, source, out, lang, std)
                data = out.read_bytes(); info = probe.audit(data)
                h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
                sections = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
                rel = next(s for s in sections if s[1] == 4)
                sym = next(s for s in sections if s[1] == 2)
                spare = next(i for i, s in enumerate(sections) if i and i != info['section_index'] and s[1] == 1)
                def check(label, patches, reason):
                    mutated = bytearray(data)
                    for offset, fmt, value in patches:
                        struct.pack_into(fmt, mutated, offset, value)
                    with self.subTest(language=std, mutation=label):
                        with self.assertRaises(ValueError) as e:
                            probe.audit(mutated)
                        self.assertEqual(str(e.exception), reason)
                r = rel[4]; w = info['witness_index']; so = sym[4]+16*w
                # Reuse unreferenced locals in place: no symbol indices or sh_info move.
                referenced = {struct.unpack_from('<I', data, r+12*i+4)[0] >> 8
                              for i in range(rel[5]//12)}
                candidates = [i for i in range(1, sym[7]) if i not in referenced
                              and i not in (info['symbol_index'], w)
                              and data[sym[4]+16*i+12] != 3]
                self.assertGreaterEqual(len(candidates), 2, 'need two unreferenced local symbols')
                section_base = bytearray(data)
                for i in candidates[:1]:
                    struct.pack_into('<IIIBBH', section_base, sym[4]+16*i,
                                     0, 0, 0, 3, 0, info['section_index'])
                self.assertEqual(probe.audit(section_base), info)
                section_symbol = sym[4]+16*candidates[0]
                second_symbol = sym[4]+16*candidates[1]
                nonzero_name = struct.unpack_from('<I', data, sym[4]+16)[0]
                self.assertNotEqual(nonzero_name, 0)
                for label, offset, fmt, value, reason in (
                    ('name', 0, '<I', nonzero_name, 'section symbol identity'),
                    ('value', 4, '<I', 1, 'section symbol identity'),
                    ('size', 8, '<I', 1, 'section symbol identity'),
                    ('undefined shndx', 14, '<H', 0, 'section symbol identity'),
                    ('reserved shndx', 14, '<H', 0xff00, 'symbol section index'),
                ):
                    mutated = bytearray(section_base)
                    struct.pack_into(fmt, mutated, section_symbol+offset, value)
                    with self.subTest(language=std, section_symbol=label):
                        with self.assertRaises(ValueError) as e:
                            probe.audit(mutated)
                        self.assertEqual(str(e.exception), reason)
                duplicate = bytearray(section_base)
                struct.pack_into('<IIIBBH', duplicate, second_symbol,
                                 0, 0, 0, 3, 0, info['section_index'])
                with self.subTest(language=std, section_symbol='duplicate target'):
                    with self.assertRaises(ValueError) as e:
                        probe.audit(duplicate)
                    self.assertEqual(str(e.exception), 'target section symbols not unique')
                for flags in (0, 3, 5, 7, 9, 17, 33):
                    check(f'ABI flags {flags}', [(36, '<I', flags)], 'RISC-V ABI flags')
                ti = next(i for i, s in enumerate(sections) if s[1] == 2)
                th = h[6] + 40*ti
                check('zero sh_info', [(th+28, '<I', 0)], 'symbol table metadata')
                for boundary in (sym[7]-1, sym[7]+1):
                    check(f'cross boundary {boundary}', [(th+28, '<I', boundary)], 'symbol binding boundary')
                check('invalid binding', [(sym[4]+16+12, '<B', 0xf4)], 'symbol binding boundary')
                check('invalid type', [(sym[4]+16+12, '<B', 5)], 'symbol type')
                check('invalid shndx', [(sym[4]+16+14, '<H', 0xff00)], 'symbol section index')
                check('section symbol name', [(sym[4]+16+12, '<B', 3)], 'section symbol identity')
                # Duplicate names without changing either symbol table layout or object pinning.
                check('duplicate function', [(sym[4]+16, '<I', struct.unpack_from('<I', data, sym[4]+16*info['symbol_index'])[0])], 'function symbol identity')
                check('duplicate witness', [(sym[4]+16, '<I', struct.unpack_from('<I', data, so)[0])], 'witness symbol identity')
                local = next(i for i in range(1, sym[7]) if data[sym[4]+16*i+12] == 4)
                alias = sym[4]+16*local
                check('local alternate function alias', [(alias+4, '<I', 0), (alias+8, '<I', 10), (alias+12, '<B', 2), (alias+14, '<H', info['section_index'])], 'additional function in leaf section')
                for bind in (1, 2):
                    check(f'nonlocal alternate function alias {bind}', [(so+4, '<I', 0), (so+8, '<I', 10), (so+12, '<B', bind*16+2), (so+14, '<H', info['section_index'])], 'additional function in leaf section')
                leaf_header = h[6]+40*info['section_index']
                check('leaf misaligned offset', [(leaf_header+16, '<I', info['section_offset']+1)], 'leaf section offset alignment')
                check('leaf offset out of bounds', [(leaf_header+16, '<I', 0xffffffff)], 'file bounds')
                for row in (1, 3):
                    check(f'relax {row} type', [(r+12*row+4, '<I', 52)], f'relocation {row} type')
                    check(f'relax {row} symbol', [(r+12*row+4, '<I', w*256+51)], f'relocation {row} symbol')
                    check(f'relax {row} addend', [(r+12*row+8, '<i', 1)], f'relocation {row} addend')
                check('hi symbol', [(r+4, '<I', (w+1)*256+26)], 'relocation 0 symbol')
                check('hi type', [(r+4, '<I', w*256+27)], 'relocation 0 type')
                check('hi addend', [(r+8, '<i', 1)], 'relocation 0 addend')
                check('hi offset', [(r, '<I', 2)], 'relocation 0 offset')
                check('relax null symbol', [(r+12+4, '<I', w*256+51)], 'relocation 1 symbol')
                check('lo symbol', [(r+24+4, '<I', 27)], 'relocation 2 symbol')
                check('lo type', [(r+24+4, '<I', w*256+26)], 'relocation 2 type')
                check('lo addend', [(r+24+8, '<i', -1)], 'relocation 2 addend')
                check('lo offset', [(r+24, '<I', 6)], 'relocation 2 offset')
                check('null entry', [(sym[4]+4, '<I', 1)], 'null symbol')
                check('duplicate section', [(h[6]+40*spare, '<I', sections[info['section_index']][0])], 'leaf section not unique')
                check('witness visibility', [(so+13, '<B', 0)], 'witness symbol identity')
                check('section bytes', [(info['section_offset'], '<B', 0)], 'leaf bytes mismatch')
                ri = next(i for i, s in enumerate(sections) if s[1] == 4)
                for field, value in ((8, 0), (12, 1), (32, 8)):
                    check(f'rela metadata {field}', [(h[6]+40*ri+field, '<I', value)], 'relocation section metadata')
                check('file span overflow', [(h[6]+40*spare+16, '<I', 0xffffffff), (h[6]+40*spare+20, '<I', 2)], 'file bounds')
                check('owner', [(h[6]+40*ri+28, '<I', 0)], 'relocation section metadata')
                check('symtab link', [(h[6]+40*ri+24, '<I', 0)], 'relocation section metadata')
                check('extra dynsym', [(h[6]+40*spare+4, '<I', 11)], 'symbol tables not unique')
                for cut in (0, 51, len(data)-1):
                    with self.subTest(language=std, truncated=cut):
                        with self.assertRaises(ValueError):
                            probe.audit(data[:cut])


if __name__ == '__main__':
    unittest.main()
