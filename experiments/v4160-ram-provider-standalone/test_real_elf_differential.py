"""Optional shared-parser ELF differential; required mode enforces all cases."""
import copy
import hashlib
import os
from pathlib import Path
import stat
import struct
import subprocess
import tempfile
import unittest

import ram_inventory as standalone

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = ROOT / 'experiments/v4160-two-leaf-offline/ram_provider_inventory.py'
PARSER = ROOT / 'src/native/tx_candidate/postpass/elf32.py'
MAX_ELF = 8 * 1024 * 1024
DEPENDENCIES = ((PARSER, '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'),
                (ORIGINAL, 'e23c067175f0c0947f24638776231a094726281a2d6ebd365ede1d3ee1352776'))


def load_dependencies():
    # Check both snapshots before executing either, then execute those exact bytes.
    sources = []
    for path, expected in DEPENDENCIES:
        raw = trusted_bytes(path)
        digest = hashlib.sha256(raw).hexdigest()
        if digest != expected:
            raise ValueError('dependency SHA256 mismatch: {} expected {} got {}'.format(path, expected, digest))
        print('dependency {} SHA256 {}'.format(path, digest))
        sources.append((path, raw))
    modules = []
    for path, raw in sources:
        namespace = {'__name__': '_ram_differential_dependency', '__file__': str(path)}
        exec(compile(raw, str(path), 'exec'), namespace)
        modules.append(namespace)
    return modules


def trusted_bytes(path):
    # This is an accidental-resource-use guard, not a hostile-file sandbox.
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NONBLOCK', 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, 'rb') as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_ELF:
            raise ValueError('ELF must be a regular file at most 8 MiB')
        raw = f.read(MAX_ELF + 1)
    if len(raw) > MAX_ELF or len(raw) != st.st_size:
        raise ValueError('ELF size changed or exceeds limit')
    return raw


def preflight(raw):
    if len(raw) < 52 or raw[:7] != b'\x7fELF\x01\x01\x01':
        raise ValueError('expected ELF32 little-endian version1')
    shoff = struct.unpack_from('<I', raw, 32)[0]
    entsize, count, names = struct.unpack_from('<HHH', raw, 46)
    if entsize != 40 or not 0 < count <= 10000 or names >= count or shoff + count * 40 > len(raw):
        raise ValueError('unsupported or oversized section table')
    symbols = relocations = 0
    for i in range(count):
        fields = struct.unpack_from('<10I', raw, shoff + i * 40)
        typ, offset, size, entry = fields[1], fields[4], fields[5], fields[9]
        if typ != 8 and offset + size > len(raw):
            raise ValueError('section outside file')
        if typ in (11, 18):
            raise ValueError('unsupported DYNSYM or SYMTAB_SHNDX')
        if typ == 2:
            if entry != 16 or size % 16: raise ValueError('invalid symbol table')
            symbols += size // 16
        if typ in (4, 9):
            if typ != 4 or entry != 12 or size % 12: raise ValueError('RELA encoding only')
            relocations += size // 12
    if symbols > 100000 or relocations > 100000:
        raise ValueError('ELF symbol or relocation count exceeds limit')


def project(elf):
    return {'kind': elf.kind,
            'sections': [{k: s[k] for k in ('index', 'name', 'flags', 'address', 'size', 'type')} for s in elf.sections],
            'symbols': [{k: s[k] for k in ('name', 'index', 'value', 'size', 'info')} for s in elf.symbols]}


def differential(elf, original):
    expected = original['inventory'](elf)
    expected.pop('sha256')
    actual = standalone.inventory(project(elf))
    if expected != actual:
        raise AssertionError('inventory mismatch: original and standalone differ')
    outcomes = []
    for verify, report in ((original['verify_placed'], expected), (standalone.verify_placed, actual)):
        try: verify(report)
        except ValueError as exc: outcomes.append(str(exc))
        else: outcomes.append('pass')
    if outcomes[0] != outcomes[1]:
        raise AssertionError('placed-policy mismatch: ' + repr(outcomes))
    return actual, outcomes[0]


def compare(path, label):
    raw = trusted_bytes(path)
    digest = hashlib.sha256(raw).hexdigest()
    preflight(raw)
    # Parser consumes precisely the bounded snapshot, not a second path read.
    class Snapshot:
        def read_bytes(self): return raw
    parser, original = load_dependencies()
    elf = parser['ELF'](Snapshot())
    report, outcome = differential(elf, original)
    after = hashlib.sha256(trusted_bytes(path)).hexdigest()
    if digest != after: raise AssertionError('fixture SHA256 changed')
    print('{} SHA256 before={} after={} hits={} policy={}'.format(
        label, digest, after, [(len(t['sections']), len(t['symbols'])) for t in report['targets']], outcome))
    return elf, original, report, outcome


def mutation_cases(elf, original):
    original_labels = original['real_metadata_controls'](elf)
    standalone_labels = standalone.metadata_controls(project(elf))
    if original_labels != standalone_labels or len(original_labels) != 6:
        raise AssertionError('original and standalone mutation control lists differ')
    def witness(e): return next(s for s in e.symbols if s['name'] == standalone.WITNESSES[0][0])
    def duplicate(e): e.symbols.append(copy.copy(witness(e)))
    def value(e): witness(e)['value'] += 1
    def size(e): witness(e)['size'] = 1
    def undefined(e): witness(e)['index'] = 0
    def section(e):
        e.sections.append(dict(index=len(e.sections), name='.negative-ram', flags=2,
                               address=standalone.TARGETS[0][0], size=1, type=8))
    def symbol(e):
        e.symbols.append(dict(name='negative_extra', index=0xfff1,
                              value=standalone.TARGETS[1][1] - 1, size=0, info=0))
    for label, mutate, expected in [('duplicate', duplicate, 'witness multiplicity'),
            ('wrong value', value, 'witness metadata'), ('nonzero size', size, 'witness metadata'),
            ('undefined witness', undefined, 'witness metadata'),
            ('overlapping allocated section', section, 'target section overlap'),
            ('extra target symbol', symbol, 'target symbol inventory')]:
        changed = copy.deepcopy(elf)
        mutate(changed)
        _, outcome = differential(changed, original)
        if not outcome.startswith(expected):
            raise AssertionError('{}: unexpected outcome {}'.format(label, outcome))
        print('metadata mutation {}: {}'.format(label, outcome))


def generate(directory, variant):
    clang, linker = os.environ.get('RAM_PROVIDER_CLANG'), os.environ.get('RAM_PROVIDER_LD')
    if not clang or not linker:
        raise ValueError('generated cases require RAM_PROVIDER_CLANG and RAM_PROVIDER_LD')
    directory = Path(directory)
    source, script = directory / (variant + '.s'), directory / (variant + '.ld')
    obj, output = directory / (variant + '.o'), directory / (variant + '.elf')
    fixture = ('.section .fixture_ram,"aw",@progbits\n.globl fixture_full\n'
               '.type fixture_full,@object\nfixture_full:\n.byte 1,2,3\n.size fixture_full, .-fixture_full\n'
               '.globl fixture_end\n.type fixture_end,@object\nfixture_end:\n.size fixture_end, 0\n')
    source.write_text('.section .text\n.globl _start\n_start:\n ret\n' +
        ('.section .negative_ram,"aw",@progbits\n.byte 0\n' if variant == 'section' else '') +
        (fixture if variant in ('rel', 'backed', 'touch') else '') +
        ('.globl rel_abs\n.set rel_abs, 0x2000bef6\n' if variant == 'rel' else ''), encoding='ascii')
    script.write_text('ENTRY(_start)\ntsl9_ab72_data = 0x2000bee7;\ntsl9_b3da_data = 0x2000bef6;\n' +
        ('negative_extra = 0x2000bef7;\n' if variant == 'symbol' else '') +
        'SECTIONS { .text 0x10000 : { *(.text) } ' +
        ('.negative_ram 0x2000bee7 : { *(.negative_ram) } ' if variant == 'section' else '') +
        ('.fixture_ram 0x2000bef5 : { *(.fixture_ram) } ' if variant == 'backed' else '') +
        ('.fixture_ram 0x2000bef3 : { *(.fixture_ram) } ' if variant == 'touch' else '') + '}\n', encoding='ascii')
    commands = [[clang, '--target=riscv32', '-march=rv32imc', '-mabi=ilp32', '-c', str(source), '-o', str(obj)]]
    if variant != 'rel':
        commands.append([linker, '-m', 'elf32lriscv', '-T', str(script), str(obj), '-o', str(output)])
    for command in commands:
        print('command:', subprocess.list2cmdline(command), flush=True)
        subprocess.run(command, check=True)
    return obj if variant == 'rel' else output


class DifferentialTests(unittest.TestCase):
    def test_real_elf(self):
        fixture = os.environ.get('RAM_PROVIDER_ELF')
        generated = os.environ.get('RAM_PROVIDER_GENERATE') == '1'
        required = os.environ.get('RAM_PROVIDER_REQUIRED') == '1'
        if not fixture and not generated:
            if required: self.fail('required mode needs RAM_PROVIDER_ELF or RAM_PROVIDER_GENERATE=1')
            self.skipTest('no ELF selected; no differential evidence')
        # Required publication gate always requires generated negative ELF cases too.
        if required and not generated:
            self.fail('required mode needs RAM_PROVIDER_GENERATE=1 for target-hit cases')
        if fixture:
            elf, original, report, outcome = compare(Path(fixture), 'existing ELF')
            if outcome == 'pass': mutation_cases(elf, original)
            elif required: self.fail('existing ELF must pass witness policy in required mode: ' + outcome)
            else: print('existing ELF does not pass; policy mutations not applicable')
        if generated:
            for variable in ('RAM_PROVIDER_CLANG', 'RAM_PROVIDER_LD'):
                tool = os.environ.get(variable)
                if not tool: raise ValueError('generated cases require ' + variable)
                print('{} version: {}'.format(variable, subprocess.check_output([tool, '--version'], text=True).strip()))
            with tempfile.TemporaryDirectory(prefix='ram-provider-', ignore_cleanup_errors=False) as temporary:
                tmp = os.environ.get('RAM_PROVIDER_KEEP_DIR') or temporary
                if tmp != temporary:
                    Path(tmp).mkdir(parents=True, exist_ok=False)
                    print('retaining non-sensitive generated artifacts in', tmp)
                elf, original, report, outcome = compare(generate(tmp, 'baseline'), 'generated baseline ELF')
                self.assertEqual(outcome, 'pass')
                self.assertEqual([(len(t['sections']), len(t['symbols'])) for t in report['targets']], [(0, 1), (0, 1)])
                mutation_cases(elf, original)
                for variant, index, expected in [('section', 0, 'target section overlap'), ('symbol', 1, 'target symbol inventory')]:
                    _, _, report, outcome = compare(generate(tmp, variant), 'generated ' + variant + ' ELF')
                    self.assertTrue(outcome.startswith(expected), outcome)
                    self.assertTrue(report['targets'][index]['sections' if variant == 'section' else 'symbols'])
                for variant in ('rel', 'backed', 'touch'):
                    elf, original, report, outcome = compare(generate(tmp, variant), 'generated ' + variant)
                    symbols = {s['name']: s for s in report['symbols']}
                    full, end = symbols['fixture_full'], symbols['fixture_end']
                    self.assertEqual(full['size'], 3)
                    self.assertEqual(end['size'], 0)
                    self.assertEqual(full['section_index'], end['section_index'])
                    if variant == 'rel':
                        self.assertEqual((report['elf_type'], full['kind'], full['value'], end['value']),
                                         (1, 'relocatable-section-offset', 0, 3))
                        self.assertEqual(outcome, 'placed ELF type')
                        self.assertEqual([s['name'] for s in report['targets'][1]['symbols']], ['rel_abs'])
                        self.assertFalse(report['targets'][1]['sections'])
                    else:
                        self.assertEqual((report['elf_type'], full['kind']), (2, 'allocated-section-backed'))
                        names = [s['name'] for s in report['targets'][1]['symbols']]
                        self.assertEqual('fixture_full' in names, variant == 'backed')
                        self.assertEqual('fixture_end' in names, variant == 'touch')
                        self.assertEqual(bool(report['targets'][1]['sections']), variant == 'backed')
                        expected = 'target section overlap' if variant == 'backed' else 'target symbol inventory'
                        self.assertTrue(outcome.startswith(expected), outcome)
                    # The boundary end is valid; extending it is rejected by both inventories.
                    changed = copy.deepcopy(elf)
                    next(s for s in changed.symbols if s['name'] == 'fixture_end')['size'] = 1
                    for inventory, argument in ((original['inventory'], changed), (standalone.inventory, project(changed))):
                        with self.assertRaisesRegex(ValueError, 'symbol outside section'):
                            inventory(argument)
        # Original does not reject these inputs, so they are standalone-only validation.
        data = project(elf)
        for mutation, message in [('tls', 'unsupported TLS'), ('xindex', 'unsupported SHN_XINDEX'), ('bad_index', 'invalid symbol section index')]:
            changed = copy.deepcopy(data)
            symbol = {'name': 'negative', 'index': 0, 'value': 0, 'size': 0, 'info': 0}
            if mutation == 'tls': symbol['info'] = 6
            elif mutation == 'xindex': symbol['index'] = 0xffff
            else: symbol['index'] = 0xfeff
            changed['symbols'].append(symbol)
            with self.subTest(mutation=mutation), self.assertRaisesRegex(ValueError, message):
                standalone.inventory(changed)


if __name__ == '__main__':
    unittest.main()
