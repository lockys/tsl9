import ast
import bisect
import copy
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
config_bytes = (ROOT / 'experiments/tsl9-original-layout/spec-v28.json').read_bytes()
if hashlib.sha256(config_bytes).hexdigest() != '57b38f3be6c287b2b3ec71d9e384c124b14a7e0e3d722cb4373899a1dc9bb8d0':
    raise RuntimeError('Dependency hash mismatch: spec-v28.json')
CONFIG = json.loads(config_bytes)
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
LD = CLANG.with_name('ld.lld.exe')
def pinned_source(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('Dependency hash mismatch: ' + str(path))
    env = {'__file__': str(path), '__name__': 'pinned_source'}
    exec(compile(data, str(path), 'exec'), env)
    return env


def pin_file(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Dependency hash mismatch: ' + str(path))


pin_file(CLANG, '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6')
pin_file(LD, 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f')
ELF = pinned_source(ROOT / CONFIG['reader'], CONFIG['reader_sha256'])['ELF']
HELPER = pinned_source(ROOT / CONFIG['shared_helper'], CONFIG['pins'][CONFIG['shared_helper']])
MODEL = pinned_source(ROOT / 'experiments/v4160-pcrel-lo12s-isolated/pcrel.py', 'b8e382e5a84e9cbc9e1cf4117b54c0105d4eb6fd8ba44775a414a010454a29c7')


def load(path):
    # Execute the copied definitions themselves, without running its CLI or resolving
    # __file__ against the copied tree. Dependencies remain the actual original ones.
    tree = ast.parse(path.read_bytes(), filename=str(path))
    names = {'need', 'lookup', 'original_value', 'validate_original', 'derive'}
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    if {n.name for n in nodes} != names:
        raise RuntimeError('guard definitions missing')
    env = {'bisect': bisect, 'hashlib': hashlib, 'json': json, 'struct': struct, 'ROOT': ROOT, 'K': CONFIG, 'B': HELPER}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), env)
    return env


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = load(HERE / 'baseline.py')
        cls.guard = load(HERE / 'candidate.py')

    def test_copy_identity_and_scoped_delta(self):
        original = (ROOT / 'experiments/tsl9-original-layout/build-v31.py').read_bytes()
        baseline = (HERE / 'baseline.py').read_bytes()
        self.assertEqual(baseline, original)
        a, b = ast.parse(baseline), ast.parse((HERE / 'candidate.py').read_bytes())
        for t in (a, b):
            t.body = [n for n in t.body if not isinstance(n, ast.FunctionDef) or n.name != 'validate_original']
        self.assertEqual(ast.dump(a), ast.dump(b))
        source = (HERE / 'candidate.py').read_text()
        block = source[source.index('        elif kind==25:'):source.index('        elif kind==1:')]
        self.assertEqual(source.replace(block, ''), baseline.decode())

    def test_real_original_strict_and_negative(self):
        for mode in ('c', 'cpp'):
            path = ROOT / CONFIG['source_component'] / mode / CONFIG['source_object']
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), CONFIG['source_sha256'])
            self.assertEqual(hashlib.sha256((ROOT / CONFIG['firmware']).read_bytes()).hexdigest(), CONFIG['firmware_sha256'])
            e = ELF(path)
            plan = self.baseline['derive'](e)
            self.assertEqual(self.baseline['validate_original'](e, plan), self.guard['validate_original'](e, plan))
            bad = copy.deepcopy(e)
            bad.relocations[0]['type'] = 250
            for guard in (self.baseline, self.guard):
                with self.assertRaisesRegex(ValueError, 'Unsupported actual relocation kind'): guard['validate_original'](bad, plan)
            bad = copy.deepcopy(e)
            owner = plan['owners'][0]
            sec = bad.sections[owner['source_section']]
            raw = bytearray(bad.raw); raw[sec['offset'] + owner['source_offset']] ^= 1; bad.raw = bytes(raw)
            for guard in (self.baseline, self.guard):
                with self.assertRaisesRegex(ValueError, 'Full original-VA equality failed'): guard['validate_original'](bad, plan)

    def test_compiler_and_linker_matrix(self):
        def restore():
            for env in (self.guard, self.baseline): env['ROOT'] = ROOT; env['K'] = CONFIG
        self.addCleanup(restore)
        # Work only inside a disposable subdirectory of this sandbox.
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            d = Path(td)
            passed, rejected = [], []
            for lang, standard in [('c', 'c11'), ('c++', 'c++17')]:
                obj = d / (lang.replace('+', 'p') + '.o')
                cmd = [str(CLANG), '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32', '-mcmodel=medany', '-mno-relax', '-ffreestanding', '-O1', '-x', lang, '-std=' + standard, '-c', str(HERE / 'fixture.c'), '-o', str(obj)]
                subprocess.run(cmd, check=True, capture_output=True)
                original = ELF(obj)
                self.assertEqual(original.header[0], 1)
                self.assertEqual([r['type'] for r in original.relocations], [23, 25])
                hi, lo = original.relocations
                self.assertEqual((hi['offset'], lo['offset']), (2, 6))
                self.assertEqual(original.symbols[lo['symbol']]['value'], 2)
                # C++ uses a mangled name for the target. Both actual linker and
                # guard resolve that same symbol; the guard sees its proven address.
                name = original.symbols[hi['symbol']]['name']
                for dest, addend in [(0x107ff, 3), (0xf801, 0), (0xf802, 0), (0x10801, 0), (0x10802, 0), (0x20004000, 0x7f99), (0x20004000, -17), (0, 0), (0xffffffff, 0)]:
                    with self.subTest(language=lang, dest=hex(dest), addend=addend):
                        blob = bytearray(obj.read_bytes())
                        rela = next(s for s in original.sections if s['type'] == 4 and s['info'] == hi['section'])
                        struct.pack_into('<i', blob, rela['offset'] + 8, addend)
                        altered = d / 'input.o'; altered.write_bytes(blob)
                        e = ELF(altered); e.symbols[hi['symbol']]['name'] = 'target_%08x' % dest
                        script = d / 'link.ld'
                        script.write_text('SECTIONS { .text 0x10000 : { *(.text) } %s = 0x%x; /DISCARD/ : { *(.comment) *(.riscv.attributes) *(.llvm_addrsig) } }\n' % (name, dest))
                        out = d / 'link.elf'
                        p = subprocess.run([str(LD), '--no-relax', '--entry=0', '-T', str(script), str(altered), '-o', str(out)], capture_output=True)
                        self.assertEqual(p.returncode, 0, p.stderr.decode(errors='replace'))
                        linked = ELF(out).data('.text')
                        rawtext = e.data(e.sections[hi['section']])
                        before_hi = int.from_bytes(rawtext[hi['offset']:hi['offset']+4], 'little')
                        before_lo = int.from_bytes(rawtext[lo['offset']:lo['offset']+4], 'little')
                        expected_pair = MODEL['patch_pair'](before_hi, before_lo, 0x10002, dest, addend)
                        actual_pair = (int.from_bytes(linked[hi['offset']:hi['offset']+4], 'little'), int.from_bytes(linked[lo['offset']:lo['offset']+4], 'little'))
                        self.assertEqual(actual_pair, expected_pair)
                        self.assertEqual(MODEL['decode_target'](*actual_pair, 0x10002), (dest + addend) & 0xffffffff)
                        self.assertEqual(MODEL['decode_s'](actual_pair[1]), MODEL['signed'](dest + addend - 0x10002, 12))
                        sec = e.sections[hi['section']]
                        owner = dict(name='probe', info=18, source_section=hi['section'], source_offset=0, bytes=sec['size'], original_PC=0x10000)
                        plan = {'owners': [owner]}
                        (d / 'fw').write_bytes(bytes(0x8000) + linked)
                        for env in (self.guard, self.baseline):
                            env['ROOT'] = d; env['K'] = {'firmware': 'fw'}
                        self.assertEqual(bytes(self.guard['validate_original'](e, plan)['probe']), linked)
                        with self.assertRaisesRegex(ValueError, 'Unsupported actual relocation kind'):
                            self.baseline['validate_original'](e, plan)
                        self.negative_matrix(e, plan)
                        self.byte_negative_matrix(e, plan, linked)
                        passed.append((lang, hex(dest), addend))
            print('\nlinker accepted:', passed, '\nlinker rejected:', rejected, flush=True)
            self.assertEqual(len(passed), 18)
            self.assertEqual(rejected, [])
            for env in (self.guard, self.baseline): env['ROOT'] = ROOT; env['K'] = CONFIG

    def negative_matrix(self, e, plan):
        hi, lo = e.relocations
        mutations = []
        def case(label, fn):
            x = copy.deepcopy(e); fn(x); mutations.append((label, x))
        case('lo addend', lambda x: x.relocations[1].update(addend=1))
        case('duplicate hi', lambda x: x.relocations.append(dict(x.relocations[0])))
        case('missing hi', lambda x: x.relocations[0].update(offset=0))
        case('unsupported', lambda x: x.relocations[1].update(type=250))
        case('null anchor', lambda x: x.relocations[1].update(symbol=0))
        case('global anchor', lambda x: x.symbols[lo['symbol']].update(info=16))
        case('anchor other', lambda x: x.symbols[lo['symbol']].update(other=2))
        case('anchor size', lambda x: x.symbols[lo['symbol']].update(size=1))
        case('duplicate lo', lambda x: x.relocations.append(dict(x.relocations[1])))
        case('wrong anchor offset', lambda x: x.symbols[lo['symbol']].update(value=0))
        case('misaligned lo', lambda x: x.relocations[1].update(offset=7))
        case('negative relocation offset', lambda x: x.relocations[1].update(offset=-1))
        case('short owner', lambda x: None)
        case('overlap', lambda x: x.relocations.append(dict(section=hi['section'],offset=hi['offset']+2,type=250,symbol=0,addend=0)))
        case('overlap from before', lambda x: x.relocations.append(dict(section=hi['section'],offset=0,type=1,symbol=hi['symbol'],addend=0)))
        def change_word(x, off, word):
            raw = bytearray(x.raw); struct.pack_into('<I', raw, x.sections[hi['section']]['offset'] + off, word); x.raw = bytes(raw)
        case('wrong hi opcode', lambda x: change_word(x, hi['offset'], 0x13))
        case('wrong lo opcode', lambda x: change_word(x, lo['offset'], 0x13))
        case('bad register', lambda x: change_word(x, lo['offset'], 0x00002023))
        case('bad store funct3', lambda x: change_word(x, lo['offset'], 0x00a5b023))
        case('out of range', lambda x: x.symbols[hi['symbol']].update(name='target_100000000'))
        case('negative target plus addend', lambda x: (x.symbols[hi['symbol']].update(name='target_00000000'), x.relocations[0].update(addend=-1)))
        case('overflow target plus addend', lambda x: (x.symbols[hi['symbol']].update(name='target_ffffffff'), x.relocations[0].update(addend=1)))
        case('out of range base compensated', lambda x: (x.symbols[hi['symbol']].update(name='target_100000000'), x.relocations[0].update(addend=-1)))
        case('HI inside longer instruction', lambda x: change_word(x, 0, 0x00000013))
        for label, x in mutations:
            with self.subTest(negative=label):
                p = copy.deepcopy(plan)
                if label == 'short owner': p['owners'][0]['bytes'] = lo['offset'] + 3
                reasons = {
                    'lo addend': 'local anchor and zero addend', 'duplicate hi': 'unique HI20',
                    'missing hi': 'unique HI20', 'unsupported': 'Unsupported actual relocation kind',
                    'null anchor': 'local anchor and zero addend', 'global anchor': 'local anchor and zero addend',
                    'anchor other': 'local anchor and zero addend', 'anchor size': 'local anchor and zero addend',
                    'duplicate lo': 'prefix or pair overlapping relocation', 'wrong anchor offset': 'raw anchor metadata',
                    'misaligned lo': 'aligned owner and instructions', 'negative relocation offset': 'One real native byte owner',
                    'short owner': 'same-owner adjacent whole instructions', 'overlap': 'unsupported relocation in section',
                    'overlap from before': 'prefix or pair overlapping relocation', 'wrong hi opcode': 'AUIPC/store register and opcode',
                    'wrong lo opcode': 'AUIPC/store register and opcode', 'bad register': 'AUIPC/store register and opcode',
                    'bad store funct3': 'AUIPC/store register and opcode', 'out of range': 'RV32 address range',
                    'negative target plus addend': 'RV32 address range', 'overflow target plus addend': 'RV32 address range',
                    'out of range base compensated': 'RV32 address range',
                    'HI inside longer instruction': 'instruction boundary'}
                with self.assertRaisesRegex(ValueError, reasons[label]): self.guard['validate_original'](x, p)
        # Split ownership in the same real section; no cross-owner pair allowed.
        p = copy.deepcopy(plan); a = p['owners'][0]; a['bytes'] = 6
        p['owners'].append(dict(name='second',info=18,source_section=hi['section'],source_offset=6,bytes=e.sections[hi['section']]['size']-6,original_PC=0x10006))
        with self.assertRaisesRegex(ValueError, 'same-owner adjacent whole instructions'): self.guard['validate_original'](e, p)
        p = copy.deepcopy(plan); p['owners'][0]['info'] = 17
        with self.assertRaisesRegex(ValueError, 'LO12_S executable code owner'): self.guard['validate_original'](e, p)
        p = copy.deepcopy(plan); del p['owners'][0]['info']
        with self.assertRaisesRegex(ValueError, 'LO12_S executable code owner'): self.guard['validate_original'](e, p)
        p = copy.deepcopy(plan); p['owners'][0]['original_PC'] += 1
        with self.assertRaisesRegex(ValueError, 'aligned owner and instructions'): self.guard['validate_original'](e, p)
        p = copy.deepcopy(plan); p['owners'][0]['source_offset'] = 1; p['owners'][0]['bytes'] -= 1
        with self.assertRaisesRegex(ValueError, 'aligned owner and instructions'): self.guard['validate_original'](e, p)

    def byte_negative_matrix(self, e, plan, linked):
        hi, lo = e.relocations
        tab = next(s for s in e.sections if s['type'] == 2)
        rela = next(s for s in e.sections if s['type'] == 4 and s['info'] == hi['section'])
        shoff = struct.unpack_from('<I', e.raw, 32)[0]
        anchor = tab['offset'] + 16 * lo['symbol']
        text = e.sections[hi['section']]['offset']
        self.assertTrue(e.header[6] & 1)
        source = (HERE / 'candidate.py').read_bytes()
        def without_check(check):
            self.assertEqual(source.count(check), 1)
            tree = ast.parse(source.replace(check, b'pass'))
            node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'validate_original')
            env = dict(self.guard)
            exec(compile(ast.Module(body=[node], type_ignores=[]), '<counterfactual>', 'exec'), env)
            return env['validate_original']
        cases = [
            ('no RVC flag', 36, '<I', e.header[6] & ~1, 'LO12_S ELF RVC flag required'),
            ('non-RVC flags', 36, '<I', 2, 'LO12_S ELF RVC flag required'),
            ('readonly section', shoff + 40 * hi['section'] + 8, '<I', 2, 'LO12_S executable code owner'),
            ('writable executable section', shoff + 40 * hi['section'] + 8, '<I', 7, 'LO12_S executable code owner'),
            ('sh_info zero', shoff + 40 * tab['index'] + 28, '<I', 0, 'symtab sh_info anchor partition'),
            ('anchor partition', shoff + 40 * tab['index'] + 28, '<I', lo['symbol'], 'symtab sh_info anchor partition'),
            ('full partition mismatch', shoff + 40 * tab['index'] + 28, '<I', tab['info'] + 1, 'symtab binding partition'),
            ('anchor other', anchor + 13, '<B', 2, 'local anchor and zero addend'),
            ('anchor size', anchor + 8, '<I', 1, 'local anchor and zero addend'),
            ('anchor value', anchor + 4, '<I', 0, 'same-owner adjacent whole instructions'),
            ('anchor odd', anchor + 4, '<I', hi['offset'] + 1, 'aligned owner and instructions'),
            ('rela type', rela['offset'] + 16, '<I', (lo['symbol'] << 8) | 250, 'Unsupported actual relocation kind'),
            ('rela offset', rela['offset'] + 12, '<I', lo['offset'] + 1, 'aligned owner and instructions'),
            ('rela addend', rela['offset'] + 20, '<i', 1, 'local anchor and zero addend'),
            ('hi opcode', text + hi['offset'], '<I', 0x13, 'AUIPC/store register and opcode'),
            ('lo opcode', text + lo['offset'], '<I', 0x13, 'AUIPC/store register and opcode'),
        ]
        for label, at, fmt, value, reason in cases:
            with self.subTest(raw_elf=label):
                blob = bytearray(e.raw); struct.pack_into(fmt, blob, at, value)
                x = ELF(bytes(blob))
                x.symbols[hi['symbol']]['name'] = e.symbols[hi['symbol']]['name']
                with self.assertRaisesRegex(ValueError, reason): self.guard['validate_original'](x, plan)
        # Equality alone accepts the same halfword-aligned pair when the raw
        # RVC bit is cleared. Removing only that guard demonstrates the gap.
        blob = bytearray(e.raw); struct.pack_into('<I', blob, 36, e.header[6] & ~1)
        x = ELF(bytes(blob)); x.symbols[hi['symbol']]['name'] = e.symbols[hi['symbol']]['name']
        no_rvc_check = without_check(b"need(e.header[6]&1,'LO12_S ELF RVC flag required')")
        self.assertEqual(bytes(no_rvc_check(x, plan)['probe']), linked)
        # Other e_flags are not interpreted: only the required RVC bit matters.
        blob = bytearray(e.raw); struct.pack_into('<I', blob, 36, e.header[6] | 2)
        x = ELF(bytes(blob)); x.symbols[hi['symbol']]['name'] = e.symbols[hi['symbol']]['name']
        self.assertEqual(bytes(self.guard['validate_original'](x, plan)['probe']), linked)
        # A readonly data owner and section must not become code just because
        # the same bytes happen to encode an AUIPC/store pair.
        blob = bytearray(e.raw); struct.pack_into('<I', blob, shoff + 40 * hi['section'] + 8, 2)
        x = ELF(bytes(blob)); x.symbols[hi['symbol']]['name'] = e.symbols[hi['symbol']]['name']
        p = copy.deepcopy(plan); p['owners'][0]['info'] = 17
        no_code_check = without_check(b"need(o.get('info')==18 and sec['type']==1 and sec['flags']==6,'LO12_S executable code owner')")
        self.assertEqual(bytes(no_code_check(x, p)['probe']), linked)
        with self.assertRaisesRegex(ValueError, 'LO12_S executable code owner'): self.guard['validate_original'](x, p)
        # Prefix relocation writes the final linked bytes; equality can hold,
        # but the unrelocated scanner is not trustworthy.
        blob = bytearray(e.raw)
        original = blob[rela['offset']:rela['offset'] + rela['size']]
        first_word = int.from_bytes(linked[:4], 'little')
        base = int(e.symbols[hi['symbol']]['name'].rsplit('_', 1)[1], 16)
        addend = ((first_word - base + 0x80000000) & 0xffffffff) - 0x80000000
        extra = struct.pack('<IIi', 0, (hi['symbol'] << 8) | 1, addend)
        newoff = len(blob); blob.extend(original[:12] + extra + original[12:])
        struct.pack_into('<II', blob, shoff + 40 * rela['index'] + 16, newoff, 36)
        x = ELF(bytes(blob)); x.symbols[hi['symbol']]['name'] = e.symbols[hi['symbol']]['name']
        self.assertEqual((base + addend) & 0xffffffff, int.from_bytes(linked[:4], 'little'))
        # Counterfactual removes only the overlap check, proving equality alone
        # accepts these bytes; it is never used as the guard under test.
        check = b"need(not (x['offset']<r['offset']+4 and x['offset']+width>o['source_offset']),'LO12_S prefix or pair overlapping relocation')"
        counterfactual = without_check(check)
        self.assertEqual(bytes(counterfactual(x, plan)['probe']), linked)
        with self.assertRaisesRegex(ValueError, 'prefix or pair overlapping relocation'):
            self.guard['validate_original'](x, plan)

        # Move the real pair after an 8-byte compressed prefix. The extra
        # R_RISCV_32 write lies entirely before the pair, yet leaves final bytes
        # identical. Reparse the edited ET_REL rather than mutating reader objects.
        blob = bytearray(e.raw); prefix = b'\x01\x00' * 4
        shifted = prefix + e.data(e.sections[hi['section']])
        at = len(blob); blob.extend(shifted)
        struct.pack_into('<II', blob, shoff + 40*hi['section'] + 16, at, len(shifted))
        for s in e.symbols:
            if s['section'] == hi['section']:
                struct.pack_into('<I', blob, tab['offset'] + 16*s['index'] + 4, s['value'] + len(prefix))
        first_word = int.from_bytes(prefix[:4], 'little')
        addend = ((first_word - base + 0x80000000) & 0xffffffff) - 0x80000000
        shifted_rela = (struct.pack('<IIi', 0, (hi['symbol'] << 8) | 1, addend) +
                        struct.pack('<IIi', hi['offset']+8, (hi['symbol'] << 8) | 23, hi['addend']) +
                        struct.pack('<IIi', lo['offset']+8, (lo['symbol'] << 8) | 25, lo['addend']))
        at = len(blob); blob.extend(shifted_rela)
        struct.pack_into('<II', blob, shoff + 40*rela['index'] + 16, at, len(shifted_rela))
        x = ELF(bytes(blob)); x.symbols[hi['symbol']]['name'] = e.symbols[hi['symbol']]['name']
        p = copy.deepcopy(plan); p['owners'][0]['bytes'] += 8
        # Account for the changed HI PC when building the independent model output.
        hw, lw = MODEL['patch_pair'](int.from_bytes(shifted[10:14], 'little'),
                                      int.from_bytes(shifted[14:18], 'little'), 0x1000a, base, hi['addend'])
        expected = bytearray(shifted); expected[10:14] = hw.to_bytes(4, 'little'); expected[14:18] = lw.to_bytes(4, 'little')
        self.assertEqual((base + addend) & 0xffffffff, int.from_bytes(expected[:4], 'little'))
        fw = self.guard['ROOT'] / 'fw'; previous = fw.read_bytes()
        try:
            fw.write_bytes(bytes(0x8000) + expected)
            self.assertEqual(bytes(counterfactual(x, p)['probe']), bytes(expected))
            with self.assertRaisesRegex(ValueError, 'prefix or pair overlapping relocation'):
                self.guard['validate_original'](x, p)
        finally:
            fw.write_bytes(previous)
        # Start a write in the previous owner and cross into this owner's
        # scanned prefix. Put it after the pair to exercise the overlap guard.
        blob2 = bytearray(blob)
        blob2[at:at+36] = shifted_rela[12:] + shifted_rela[:12]
        x = ELF(bytes(blob2)); x.symbols[hi['symbol']]['name'] = e.symbols[hi['symbol']]['name']
        p['owners'][0].update(source_offset=2, original_PC=0x10002, bytes=len(shifted)-2)
        p['owners'].append(dict(name='before', info=18, source_section=hi['section'], source_offset=0, bytes=2, original_PC=0x10000))
        with self.assertRaisesRegex(ValueError, 'prefix or pair overlapping relocation'):
            self.guard['validate_original'](x, p)


if __name__ == '__main__':
    unittest.main(verbosity=2)
