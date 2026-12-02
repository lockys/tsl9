import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import probe


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw, flags, elf = probe.inputs()
        cls.raw = raw
        with tempfile.TemporaryDirectory(prefix='d472-controls-') as tmp:
            d = Path(tmp)
            env = os.environ.copy(); env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
            objs = []
            for form, data in [('original', raw), ('split', probe.split(raw))]:
                source, obj = d / (form + '.c'), d / (form + '.o')
                source.write_bytes(data)
                cmd = [str(probe.TOOL), *flags['c'], '-c', str(source), '-o', str(obj)]
                subprocess.run(cmd, cwd=d, env=env, check=True, capture_output=True, timeout=120)
                objs.append(elf(obj.read_bytes()))
            cls.a, cls.b = objs

    def test_cli_reports_bounded_scope(self):
        script = Path(__file__).resolve().with_name('probe.py')
        result = subprocess.run([os.sys.executable, '-E', '-B', str(script)],
                                capture_output=True, text=True, timeout=180)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload['status'], 'BOUNDED_OBSERVATION_MATCHED')
        for key in ('replacement_unit_tested', 'link_tested', 'abi_tested', 'full_bin_tested'):
            self.assertIs(payload[key], False)
        self.assertEqual(set(payload['observations']), {'c', 'cpp'})
        self.assertIn('object sha256 [c original]:', result.stderr)

    def test_projection(self):
        result = probe.compare(self.a, self.b)
        self.assertEqual((result['sections'], result['symbols'], result['relocations']), (48, 92, 10))
        self.assertEqual((result['addrsig_original'][0], result['addrsig_split'][0]), (45, 44))

    def test_source_mutation_and_duplicate_rejected(self):
        for raw in (self.raw.replace(probe.BLOCK, b'', 1), self.raw + probe.BLOCK, self.raw.replace(b'1296u', b'1297u', 1)):
            with self.subTest(length=len(raw)):
                with self.assertRaises(ValueError): probe.split(raw)

    def test_retained_section_mutation_rejected(self):
        b = copy.deepcopy(self.b)
        sec = next(s for s in b.sections if s['name'].startswith('.text.') and s['size'])
        sec['flags'] ^= 1
        with self.assertRaises(ValueError): probe.compare(self.a, b)

    def test_retained_symbol_mutation_rejected(self):
        b = copy.deepcopy(self.b)
        sym = next(s for s in b.symbols if s['name'].startswith('tsl9_'))
        sym['size'] += 1
        with self.assertRaises(ValueError): probe.compare(self.a, b)

    def test_relocation_mutations_rejected(self):
        for field in ('offset', 'type', 'addend', 'symbol'):
            with self.subTest(field=field):
                b = copy.deepcopy(self.b)
                b.relocations[0][field] += 1
                with self.assertRaises(ValueError): probe.compare(self.a, b)

    def test_leaf_mutation_rejected(self):
        a = copy.deepcopy(self.a)
        next(s for s in a.sections if s['name'] == probe.SECTION)['size'] -= 1
        with self.assertRaises(ValueError): probe.compare(a, self.b)

    def test_leaf_alias_rejected(self):
        a = copy.deepcopy(self.a)
        alias = copy.deepcopy(next(s for s in a.symbols if s['name'] == probe.NAME))
        alias['name'] = 'leaf_alias'
        alias['index'] = len(a.symbols)
        a.symbols.append(alias)
        with self.assertRaisesRegex(ValueError, 'unexpected leaf-owned symbols'):
            probe.project(a, 'original')
        a.relocations[0]['symbol'] = alias['index']
        with self.assertRaisesRegex(ValueError, 'incoming leaf relocation unsupported'):
            probe.project(a, 'original')

    def test_addrsig_observation_rejected(self):
        for form, obj in (('original', self.a), ('split', self.b)):
            for mutation in ('missing', 'empty', 'changed'):
                with self.subTest(form=form, mutation=mutation):
                    e = copy.deepcopy(obj)
                    section = next(s for s in e.sections if s['name'] == '.llvm_addrsig')
                    if mutation == 'missing':
                        section['type'] = 0
                    elif mutation == 'empty':
                        section['size'] = 0
                    else:
                        raw = bytearray(e.raw)
                        raw[section['offset']] ^= 1
                        e.raw = bytes(raw)
                    with self.assertRaises(ValueError):
                        probe.project(e, form)

    def test_addrsig_real_projection_and_link(self):
        a, b = probe.project(self.a, 'original'), probe.project(self.b, 'split')
        self.assertEqual((len(a[4]), len(b[4])), (45, 44))
        probe.compare_addrsig(a[4], b[4])
        for obj, form in ((self.a, 'original'), (self.b, 'split')):
            e = copy.deepcopy(obj)
            next(s for s in e.sections if s['name'] == '.llvm_addrsig')['link'] = 0
            with self.assertRaisesRegex(ValueError, 'symbol table link'):
                probe.project(e, form)

    def test_addrsig_project_malformed_data(self):
        for data, message in ((b'\x80', 'truncated addrsig ULEB128'),
                              (b'\xff\xff\xff\xff\x10', 'addrsig ULEB128 overflow'),
                              (b'\x80\x20', 'addrsig symbol index out of range')):
            with self.subTest(data=data):
                e = copy.deepcopy(self.a)
                section = next(s for s in e.sections if s['name'] == '.llvm_addrsig')
                raw = bytearray(e.raw)
                raw[section['offset']:section['offset'] + len(data)] = data
                e.raw = bytes(raw)
                section['size'] = len(data)
                with self.assertRaisesRegex(ValueError, '^' + message + '$'):
                    probe.project_addrsig(e, section, e.symbols)
                with self.assertRaisesRegex(ValueError, '^' + message + '$'):
                    probe.project(e, 'original')

    def test_addrsig_project_symbol_table_links(self):
        for mutation in ('zero tables', 'multiple tables', 'non-symbol link'):
            with self.subTest(mutation=mutation):
                e = copy.deepcopy(self.a)
                section = next(s for s in e.sections if s['name'] == '.llvm_addrsig')
                table = next(s for s in e.sections if s['type'] == 2)
                if mutation == 'zero tables':
                    table['type'] = 0
                elif mutation == 'multiple tables':
                    e.sections.append(copy.deepcopy(table))
                else:
                    section['link'] = next(s['index'] for s in e.sections if s['type'] not in (0, 2))
                with self.assertRaisesRegex(ValueError, '^addrsig symbol table link$'):
                    probe.project_addrsig(e, section, e.symbols)

    def test_addrsig_decode_bounds(self):
        self.assertEqual(probe.decode_addrsig(b'\x00\x80\x01', 129), [0, 128])
        self.assertEqual(probe.decode_addrsig(b'\xff\x1f', 4096), [4095])
        # Non-minimal encodings are intentionally accepted within the bounds.
        self.assertEqual(probe.decode_addrsig(b'\x80\x00\x80\x80\x80\x80\x00', 1), [0, 0])
        for length in range(1, 5):
            with self.subTest(continuations=length):
                with self.assertRaisesRegex(ValueError, '^truncated addrsig ULEB128$'):
                    probe.decode_addrsig(b'\x80' * length, 4096)
        # Maximum 32-bit value is valid ULEB128 but exceeds the table bound.
        with self.assertRaisesRegex(ValueError, '^addrsig symbol index out of range$'):
            probe.decode_addrsig(b'\xff\xff\xff\xff\x0f', 4096)
        for data, count in ((b'\x80', 1), (b'\xff\xff\xff\xff\x10', 4096),
                            (b'\x80\x80\x80\x80\x80\x00', 4096),
                            (b'\x01', 1), (b'\x00' * 4097, 1),
                            (b'\x00', 4097)):
            with self.subTest(data=data[:8], count=count):
                with self.assertRaises(ValueError): probe.decode_addrsig(data, count)

    def test_addrsig_identity_order_and_leaf_controls(self):
        leaf = (probe.NAME, 0, 10, 18, 0, probe.SECTION)
        x = ('x', 1, 2, 3, 4, '.text.x')
        y = ('y', 2, 3, 4, 5, '.text.y')
        probe.compare_addrsig([x, leaf, y], [x, y])
        for original, split in (([x, y], [x, y]), ([leaf, leaf], []),
                                ([x, leaf, y], [y, x]), ([x, leaf], [leaf]),
                                ([x, leaf], [('x', 1, 2, 3, 5, '.text.x')])):
            with self.subTest(original=original, split=split):
                with self.assertRaises(ValueError): probe.compare_addrsig(original, split)
        for field in range(6):
            changed = list(x)
            changed[field] = changed[field] + 1 if isinstance(changed[field], int) else changed[field] + '!'
            with self.subTest(field=field):
                with self.assertRaises(ValueError): probe.compare_addrsig([x, leaf], [tuple(changed)])

    def test_inventory_bound(self):
        b = copy.deepcopy(self.b)
        b.relocations *= 410
        with self.assertRaises(ValueError): probe.compare(self.a, b)

if __name__ == '__main__':
    unittest.main()
