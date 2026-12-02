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
import probe

HERE = Path(__file__).resolve().parent

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(dir=HERE)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.out = Path(cls.temp.name)/'out'
        cls.result = subprocess.run([sys.executable, *(['-O'] * sys.flags.optimize), '-B', str(HERE/'probe.py'), '--out', str(cls.out)], capture_output=True, text=True)
        if cls.result.returncode:
            raise RuntimeError(cls.result.stdout + cls.result.stderr)

    def test_end_to_end(self):
        summary = json.loads((self.out/'summary.json').read_text())
        self.assertEqual(json.loads(self.result.stdout), summary)
        self.assertTrue(summary['passed'])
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
        expected = {'normal': ('03c521058280', '0x20004000', '0x20004052'),
                    'witness_plus_1': ('03c531058280', '0x20004000', '0x20004053'),
                    'gp_plus_1': ('03c511058280', '0x20004001', '0x20004052'),
                    'shifted_pair': ('03c521058280', '0x20004100', '0x20004152'),
                    'pic': ('1745ff1f0345a5c48280', '0x20004000', '0x20004052'),
                    'no_relax': ('37450020034525058280', '0x20004000', '0x20004052'),
                    'signed': ('038521058280', '0x20004000', '0x20004052')}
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
                self.assertEqual(case['correct_addresses'], name not in ('witness_plus_1', 'gp_plus_1', 'shifted_pair'))
                self.assertIn('LINKED DISASSEMBLY:', evidence)

    def test_caller(self):
        self.assertEqual(probe.jal(bytes.fromhex('efc0ffa5'), 0x139aa), (1, 0x10408))
        with self.assertRaises(ValueError): probe.jal(b'\0'*4, 0x139aa)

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
        struct.pack_into('<I', mapping, h[5]+covering[0]*h[9]+4, segments[covering[0]][1]+1)
        with self.assertRaisesRegex(ValueError, '^leaf not mapped executable$'):
            probe.section(mapping)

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
