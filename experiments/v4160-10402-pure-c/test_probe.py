import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import probe

HERE = Path(__file__).resolve().parent

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(dir=HERE)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.out = Path(cls.temp.name)/'out'
        cls.result = subprocess.run([sys.executable, *(['-O'] * sys.flags.optimize), '-B', str(HERE/'probe.py'), '--out', str(cls.out)], capture_output=True, text=True)
        if cls.result.returncode != 1 or not (cls.out/'summary.json').exists():
            raise RuntimeError(cls.result.stdout + cls.result.stderr)

    def test_end_to_end(self):
        summary = json.loads((self.out/'summary.json').read_text())
        self.assertEqual(json.loads(self.result.stdout), summary)
        self.assertEqual(summary['schema'], 'isolated-leaf-v2')
        original = probe.BIN.read_bytes()
        self.assertEqual(summary['caller'], {'pc': '0x10470', 'bytes': original[0x8470:0x8474].hex(), 'rd': 1, 'target': '0x10402'})
        self.assertEqual(summary['caller']['bytes'], 'eff03ff9')
        self.assertFalse(summary['passed'])
        self.assertTrue(summary['isolated_leaf_checks_passed'])
        self.assertEqual(summary['sha256'], probe.SHA)
        self.assertEqual(summary['probe_sha256'], hashlib.sha256((HERE/'probe.py').read_bytes()).hexdigest())
        self.assertEqual(summary['source_sha256'], hashlib.sha256((HERE/'leaf.c').read_bytes()).hexdigest())
        self.assertEqual(summary['source_sha256'], probe.LEAF_SHA)
        self.assertEqual(summary['python'], {'version': sys.version, 'optimize': sys.flags.optimize})
        tools = [probe.TOOLS/(n + ('.exe' if os.name == 'nt' else '')) for n in ('clang', 'ld.lld', 'llvm-readelf', 'llvm-objdump')]
        versions = {}
        for t in tools:
            r = subprocess.run([str(t), '--version'], check=True, capture_output=True, text=True)
            versions[str(t)] = r.stdout + r.stderr
        self.assertEqual(summary['tools'], versions)
        expected = {'normal': ('03d501058280', '0x20004000', '0x20004050'),
                    'witness_plus_2': ('03d521058280', '0x20004000', '0x20004052'),
                    'gp_plus_2': ('03d5e1048280', '0x20004002', '0x20004050'),
                    'shifted_pair': ('03d501058280', '0x20004100', '0x20004150'),
                    'pic': ('1745ff1f0355e5c48280', '0x20004000', '0x20004050'),
                    'no_relax': ('37450020035505058280', '0x20004000', '0x20004050'),
                    'signed': ('039501058280', '0x20004000', '0x20004050')}
        cases = {case['id']: case for case in summary['cases']}
        self.assertEqual(len(summary['cases']), 16)
        self.assertEqual(set(cases), {lang+'_'+name for lang in ('c', 'cpp') for name in (*probe.CASE_BYTES, 'missing')})
        for ident, case in cases.items():
            name = ident.split('_', 1)[1]
            d = self.out/ident
            evidence = (d/'evidence.txt').read_text(encoding='utf-8')
            self.assertIn('OBJECT DISASSEMBLY:', evidence)
            if name == 'missing':
                self.assertEqual(case, {'id': ident, 'expected_link_failure': True})
                self.assertFalse((d/'leaf.elf').exists())
                probe.check_missing(evidence.split('\nLINK FAILURE:\n', 1)[1], d/'leaf.o')
            else:
                idx, payload = probe.section((d/'leaf.elf').read_bytes())
                self.assertEqual((payload.hex(), case['gp'], case['witness']), expected[name])
                self.assertEqual(case['bytes'], payload.hex())
                self.assertEqual(case['exact'], payload == probe.EXPECTED)
                self.assertEqual(case['correct_addresses'], name not in ('witness_plus_2', 'gp_plus_2', 'shifted_pair'))
                loads = {'normal': (5, 80), 'witness_plus_2': (5, 82), 'gp_plus_2': (5, 78), 'signed': (1, 80)}
                if name in loads:
                    funct3, imm = loads[name]
                    expected_load = {'opcode': 3, 'rd': 10, 'rs1': 3, 'funct3': funct3, 'imm': imm}
                    word = int.from_bytes(payload[:4], 'little')
                    imm12 = (word >> 20) & 0xfff
                    independently_decoded = {'opcode': word & 0x7f, 'rd': (word >> 7) & 31,
                                             'funct3': (word >> 12) & 7, 'rs1': (word >> 15) & 31,
                                             'imm': imm12 - 0x1000 if imm12 & 0x800 else imm12}
                    self.assertEqual(independently_decoded, expected_load)
                    self.assertEqual(case['load'], expected_load)
                self.assertIn('LINKED DISASSEMBLY:', evidence)

    def test_caller(self):
        self.assertEqual(probe.jal(bytes.fromhex('eff03ff9'), 0x10470), (1, 0x10402))
        with self.assertRaises(ValueError): probe.jal(b'\0'*4, 0x10470)
        # Test the post-hash guard directly: a changed BIN cannot pass the real hash.
        original = probe.BIN.read_bytes()
        self.assertEqual(probe.check_reference(original).hex(), 'eff03ff9')
        for replacement, error in [(bytes.fromhex('6ff03ff9'), 'caller JAL rd/target mismatch'),
                                   (b'\0'*4, 'reference is not JAL')]:
            changed = bytearray(original)
            changed[0x8470:0x8474] = replacement
            self.assertNotEqual(hashlib.sha256(changed).hexdigest(), probe.SHA)
            with self.subTest(replacement=replacement), self.assertRaisesRegex(ValueError, '^'+error+'$'):
                probe.check_reference(changed)

    def test_caller_failure_writes_no_summary(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            mutated = bytearray(probe.BIN.read_bytes())
            mutated[0x8470:0x8474] = bytes.fromhex('6ff03ff9')
            fixture = Path(tmp)/'fixture.bin'
            fixture.write_bytes(mutated)
            out = Path(tmp)/'out'
            # Override only the expected digest to reach the downstream caller guard;
            # this fixture is not accepted by the real BIN identity check.
            with mock.patch.object(probe, 'BIN', fixture), mock.patch.object(probe, 'SHA', hashlib.sha256(mutated).hexdigest()), mock.patch.object(sys, 'argv', ['probe.py', '--out', str(out)]):
                with self.assertRaisesRegex(ValueError, '^caller JAL rd/target mismatch$'):
                    probe.main()
            self.assertFalse(out.exists())
            self.assertFalse((out/'summary.json').exists())

    def test_object_relocation_and_linkage_guards(self):
        text = (self.out/'c_normal/evidence.txt').read_text().split('\nOBJECT DISASSEMBLY:')[0]
        probe.check_object(text, False)
        for before, after, error in [('R_RISCV_HI20', 'R_RISCV_NONE', 'object relocation identity'), ('R_RISCV_LO12_I', 'R_RISCV_NONE', 'object relocation identity'), ('R_RISCV_RELAX', 'R_RISCV_NONE', 'object relocation identity'), ('witness + 0', 'other + 0', 'object relocation addend/name'), ('GLOBAL HIDDEN    UND witness', 'GLOBAL DEFAULT   UND witness', 'object witness linkage')]:
            self.assertIn(before, text)
            with self.subTest(before=before), self.assertRaisesRegex(ValueError, '^'+re.escape(error)+'$'):
                probe.check_object(text.replace(before, after), False)

    def test_leaf_bytes_mutation(self):
        for name, expected in probe.CASE_BYTES.items():
            payload = bytes.fromhex(expected)
            probe.check_bytes(name, payload)
            altered = bytes([payload[0] ^ 1]) + payload[1:]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, '^'+name+': unexpected bytes '+altered.hex()+'$'):
                probe.check_bytes(name, altered)

    def test_linked_elf_mutations(self):
        # Targeted checks against a saved real link, not a general adversarial ELF parser.
        data = (self.out/'c_normal/leaf.elf').read_bytes()
        h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
        self.assertEqual((h[11], h[9]), (40, 32))
        sections = [struct.unpack_from('<10I', data, h[6]+i*h[11]) for i in range(h[12])]
        idx, payload = probe.section(data)
        leaf = sections[idx]
        self.assertEqual(payload, probe.EXPECTED)
        probe.check_bytes('normal', payload)

        # A decoy outside every ELF section must not satisfy the byte guard.
        altered = bytearray(data)
        altered[leaf[4]] ^= 1
        outside = len(altered)
        self.assertTrue(all(s[1] == 8 or s[4]+s[5] <= outside for s in sections))
        altered.extend(payload)
        self.assertEqual(altered[outside:], payload)
        mutated_idx, mutated_payload = probe.section(altered)
        self.assertEqual(mutated_idx, idx)
        self.assertEqual(mutated_payload, bytes([payload[0] ^ 1])+payload[1:])
        with self.assertRaisesRegex(ValueError, '^normal: unexpected bytes '+mutated_payload.hex()+'$'):
            probe.check_bytes('normal', mutated_payload)

        # Change only the file offset mapping of the executable PT_LOAD covering .leaf.
        segments = [struct.unpack_from('<8I', data, h[5]+i*h[9]) for i in range(h[10])]
        covering = [i for i, p in enumerate(segments) if p[0] == 1 and p[6] & 1 and p[2] <= leaf[3] and leaf[3]+leaf[5] <= p[2]+p[4] and leaf[4]-p[1] == leaf[3]-p[2]]
        self.assertEqual(len(covering), 1)
        mapping = bytearray(data)
        base = h[5]+covering[0]*h[9]
        struct.pack_into('<I', mapping, base+4, segments[covering[0]][1]-1)
        struct.pack_into('<I', mapping, base+16, segments[covering[0]][4]+1)
        struct.pack_into('<I', mapping, base+20, segments[covering[0]][5]+1)
        with self.assertRaisesRegex(ValueError, f'^PT_LOAD {covering[0]} mapping conflict$'):
            probe.section(mapping)

        # Mutate real current-run headers; preserve all other bytes.
        load = covering[0]
        lp = h[5]+load*h[9]
        leaf_header = h[6]+idx*h[11]
        spare = next(i for i, p in enumerate(segments) if p[0] != 1)
        alloc_spare = next(i for i, s in enumerate(sections) if i != idx and not s[2] & 2)
        sh = h[6]+alloc_spare*h[11]
        def check_mutation(label, changes, error):
            changed = bytearray(data)
            for offset, value in changes:
                struct.pack_into('<I', changed, offset, value)
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, '^'+re.escape(error)+'$'):
                probe.section(changed)
        check_mutation('writable', [(leaf_header+8, 7)], 'leaf section bounds/flags')
        check_mutation('alloc vma overflow', [(sh+8, 2), (sh+12, 0xffffffff), (sh+20, 2)], f'alloc section {alloc_spare} VMA overflow')
        check_mutation('alloc file overflow', [(sh+4, 1), (sh+8, 2), (sh+12, 0), (sh+16, 0xffffffff), (sh+20, 2)], f'alloc section {alloc_spare} file overflow')
        check_mutation('alloc vma overlap', [(sh+4, 8), (sh+8, 2), (sh+12, leaf[3]), (sh+20, 1)], f'alloc section {alloc_spare} VMA overlap')
        check_mutation('alloc file overlap', [(sh+4, 1), (sh+8, 2), (sh+12, 0), (sh+16, leaf[4]), (sh+20, 1)], f'alloc section {alloc_spare} file overlap')
        for side, start in [('left', leaf[3]-1), ('right', leaf[3]+leaf[5]-1)]:
            check_mutation('alloc VMA '+side, [(sh+4, 8), (sh+8, 2), (sh+12, start), (sh+20, 2)], f'alloc section {alloc_spare} VMA overlap')
        for side, start in [('left', leaf[4]-1), ('right', leaf[4]+leaf[5]-1)]:
            check_mutation('alloc file '+side, [(sh+4, 1), (sh+8, 2), (sh+12, 0), (sh+16, start), (sh+20, 2)], f'alloc section {alloc_spare} file overlap')
        for side, start in [('left', leaf[4]-1), ('right', leaf[4]+leaf[5]-1), ('inside', leaf[4])]:
            changed = bytearray(data)
            struct.pack_into('<8I', changed, h[5]+spare*h[9], 1, start, 0x30000, 0, 2, 2, 4, 1)
            with self.subTest(load_file_overlap=side), self.assertRaisesRegex(ValueError, f'^PT_LOAD {spare} file overlap$'):
                probe.section(changed)
        check_mutation('load vma overflow', [(lp+8, 0xffffffff), (lp+20, 2)], f'PT_LOAD {load} VMA overflow')
        check_mutation('load file overflow', [(lp+4, 0xffffffff), (lp+16, 2)], f'PT_LOAD {load} file overflow')
        check_mutation('filesz greater', [(lp+20, segments[load][4]-1)], f'PT_LOAD {load} filesz exceeds memsz')
        check_mutation('non executable', [(lp+24, 4)], f'PT_LOAD {load} not executable')
        check_mutation('partial', [(lp+8, leaf[3]+1), (lp+20, 1), (lp+16, 1)], f'PT_LOAD {load} partial VMA coverage')
        copy = list(segments[load])
        for label, values in [('duplicate', copy), ('partial second', [1, leaf[4], leaf[3]+1, 0, 1, 1, 1, 1])]:
            changed = bytearray(data)
            struct.pack_into('<8I', changed, h[5]+spare*h[9], *values)
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, '^leaf must intersect exactly one PT_LOAD$'):
                probe.section(changed)

        # Locate get_witness through the linked symtab and its linked string table.
        symtabs = [s for s in sections if s[1] == 2]
        self.assertEqual(len(symtabs), 1)
        symtab = symtabs[0]
        self.assertEqual(symtab[9], 16)
        strings = sections[symtab[6]]
        strdata = data[strings[4]:strings[4]+strings[5]]
        entries = [symtab[4]+i*symtab[9] for i in range(symtab[5]//symtab[9])]
        matches = [off for off in entries if strdata[struct.unpack_from('<I', data, off)[0]:].split(b'\0', 1)[0] == b'get_witness']
        self.assertEqual(len(matches), 1)
        off = matches[0]+14  # Elf32_Sym.st_shndx
        self.assertEqual(struct.unpack_from('<H', data, off)[0], idx)
        readelf = probe.TOOLS / ('llvm-readelf.exe' if os.name == 'nt' else 'llvm-readelf')
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            elf = Path(tmp)/'leaf.elf'
            def linked_symbols(contents):
                elf.write_bytes(contents)
                return probe.symbols(subprocess.run([str(readelf), '-sW', str(elf)], check=True, capture_output=True, text=True).stdout)
            probe.check_leaf_symbol(linked_symbols(data), idx, payload)
            changed = bytearray(data)
            struct.pack_into('<H', changed, off, 0)  # SHN_UNDEF
            syms = linked_symbols(changed)
            self.assertEqual(syms['get_witness'][0][5], 'UND')
            with self.assertRaisesRegex(ValueError, '^leaf symbol bounds/linkage$'):
                probe.check_leaf_symbol(syms, idx, payload)

    def test_relocation_mutations(self):
        for mode in ('normal', 'pic'):
            text = (self.out/f'c_{mode}/evidence.txt').read_text().split('\nOBJECT DISASSEMBLY:')[0]
            pic = mode == 'pic'
            probe.check_object(text, pic)
            lines = text.splitlines(keepends=True)
            reloc = next(i for i, line in enumerate(lines) if line.startswith('00000000  ') and 'R_RISCV_' in line)
            mutations = [
                ('offset', lines[reloc], lines[reloc].replace('00000000', '00000002', 1), 'object relocation identity'),
                ('addend', lines[reloc], lines[reloc].replace('witness + 0', 'witness + 1'), 'object relocation addend/name'),
                ('witness', lines[reloc], lines[reloc].replace('witness + 0', 'other + 0'), 'object relocation addend/name'),
                ('null', lines[reloc+1], lines[reloc+1].replace('00000033', '00000133'), 'object relocation identity'),
                ('duplicate', lines[reloc], lines[reloc]*2, 'object relocation count'),
                ('missing', lines[reloc], '', 'object relocation count'),
            ]
            target = next(line for line in lines if '.rela.leaf ' in line and ' RELA ' in line)
            mutations.append(('target', target, target.replace('   3  4', '   2  4'), 'object relocation section'))
            for label, before, after, error in mutations:
                with self.subTest(mode=mode, mutation=label):
                    self.assertNotEqual(before, after)
                    with self.assertRaisesRegex(ValueError, '^'+error+'$'):
                        probe.check_object(text.replace(before, after, 1), pic)

    def test_missing_diagnostic(self):
        obj = Path('somewhere/leaf.o')
        good = 'ld.lld: error: undefined hidden symbol: witness\n>>> referenced by leaf.c\n>>>               '+str(obj)+':(get_witness)\n'
        probe.check_missing(good, obj)
        probe.check_missing(good + good.split('\n', 1)[1], obj)
        for bad in (good.replace('hidden ', ''), good.replace('witness', 'other', 1),
                    good + 'ld.lld: error: another error\n', good + 'warning: extra\n',
                    good + good, good.replace('leaf.c', 'other.c'), good.replace('get_witness', 'other'),
                    good.split('\n', 1)[0]+'\n', good+'>>> referenced by leaf.c\n'):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, '^unexpected missing link diagnostic$'):
                probe.check_missing(bad, obj)

    def test_gp_identity(self):
        good = (0x20004000, 0, 'NOTYPE', 'GLOBAL', 'DEFAULT', 'ABS')
        probe.check_gp({'__global_pointer$': [good]}, good[0])
        for entries in ([good, good], [(good[0]+1, *good[1:])],
                        [(good[0], 0, 'OBJECT', *good[3:])],
                        [(*good[:5], '1')], [(good[0], 0, 'NOTYPE', 'LOCAL', 'DEFAULT', 'ABS')],
                        [(good[0], 0, 'NOTYPE', 'GLOBAL', 'HIDDEN', 'ABS')],
                        [(good[0], 1, *good[2:])]):
            with self.subTest(entries=entries), self.assertRaisesRegex(ValueError, '^linked gp identity$'):
                probe.check_gp({'__global_pointer$': entries}, good[0])

    def test_object_exact_mutations(self):
        for mode in ('normal', 'pic'):
            text = (self.out/f'c_{mode}/evidence.txt').read_text().split('\nOBJECT DISASSEMBLY:')[0]
            lines = text.splitlines(keepends=True)
            leaf = next(x for x in lines if '] .leaf ' in x and 'PROGBITS' in x)
            relsec = next(x for x in lines if '] .rela.leaf ' in x and 'RELA' in x)
            sym = next(x for x in lines if x.rstrip().endswith(' get_witness'))
            witness = next(x for x in lines if x.rstrip().endswith(' UND witness'))
            hirow = next(x for x in lines if 'R_RISCV_' in x and 'witness + 0' in x)
            parts = hirow.split()
            changed_info = hirow.replace(parts[1], f'{int(parts[1], 16) + 0x100:08x}', 1)
            mutations = [(leaf, leaf*2, 'object leaf section not unique'),
                         (sym, sym*2, 'object C linkage'),
                         (sym, sym.replace('   10 FUNC', '    9 FUNC'), 'object leaf symbol bounds/linkage'),
                         (relsec, relsec.replace('  9   3  4', '  8   3  4'), 'object relocation symbol table'),
                         (hirow, changed_info, 'object relocation identity'),
                         (witness, witness*2, 'object witness linkage')]
            if mode == 'pic':
                anchor = next(x for x in lines if x.rstrip().endswith(' .Lpcrel_hi0'))
                lorow = next(x for x in lines if 'R_RISCV_PCREL_LO12_I' in x)
                info = lorow.split()[1]
                mutations += [(anchor, anchor.replace('LOCAL  DEFAULT', 'GLOBAL DEFAULT'), 'object PIC anchor'),
                              (anchor, anchor*2, 'object PIC anchor'),
                              (lorow, lorow.replace(info, f'{int(info, 16)+0x100:08x}', 1), 'object relocation identity')]
            for before, after, error in mutations:
                with self.subTest(mode=mode, error=error, before=before):
                    self.assertNotEqual(before, after)
                    with self.assertRaisesRegex(ValueError, '^'+error+'$'):
                        probe.check_object(text.replace(before, after, 1), mode == 'pic')

    def test_source_pin(self):
        source = (HERE/'leaf.c').read_bytes()
        probe.check_source(source)
        with self.assertRaisesRegex(ValueError, '^leaf source identity mismatch$'):
            probe.check_source(source + b' ')

    def test_output_refusal(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            marker = Path(tmp)/'marker'; marker.write_bytes(b'untouched')
            flags = ['-O'] if not __debug__ else []
            r = subprocess.run([sys.executable, *flags, '-B', str(HERE/'probe.py'), '--out', tmp], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('ValueError: output already exists', r.stderr)
            self.assertEqual(marker.read_bytes(), b'untouched')

if __name__ == '__main__': unittest.main()
