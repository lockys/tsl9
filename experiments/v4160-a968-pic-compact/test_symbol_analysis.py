import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('symbol_analysis', HERE / 'symbol_analysis.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class SymbolAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = m.load_dependencies()
        cls.elf = cls.audit['ELF'](cls.audit['BASE'] / 'NOT-FLASHABLE-candidate-aliases-c.o')

    def test_replay_both_modes(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            m.main()
        result = json.loads(out.getvalue())
        self.assertEqual(set(result['modes']), {'c', 'cpp'})
        self.assertIn('not supply-chain', result['trust'])
        for mode in result['modes'].values():
            self.assertTrue(mode['symbols'])
            for row in mode['symbols']:
                if row['classification'] == 'undefined_global_state_byte':
                    self.assertEqual((row['binding'], row['section'], row['visibility']),
                                     ('GLOBAL', 'SPECIAL:UND', 'HIDDEN'))
                if row['name'] == '.Lpcrel_hi0':
                    self.assertNotIn('its LO relocation refers', row['binding_impact'])

    def test_loader_pin_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / 'diagnose.py'
            fake.write_text('raise AssertionError("executed")', encoding='utf-8')
            with patch.object(m, 'DIAGNOSE', fake), self.assertRaisesRegex(ValueError, 'loader pin mismatch'):
                m.load_dependencies()

    def test_dependency_pins_before_execution(self):
        original = Path.read_bytes
        for target in ('audit.py', 'elf32.py'):
            def altered(path):
                if path.name == target:
                    return b'raise AssertionError("executed")'
                return original(path)
            with self.subTest(target=target), patch.object(Path, 'read_bytes', altered):
                with self.assertRaisesRegex(ValueError, 'dependency pin mismatch'):
                    m.load_dependencies()

    def test_section_indices(self):
        sym = dict(self.elf.symbols[0])
        for index, expected in ((0, 'SPECIAL:UND'), (0xfff1, 'SPECIAL:ABS'), (0xfff2, 'SPECIAL:COMMON')):
            sym['index'] = index
            self.assertEqual(m.section(self.elf, sym), expected)
        for index in (len(self.elf.sections), 0xff00, 0xfff0, 0xfff3, 0xffff):
            sym['index'] = index
            with self.subTest(index=index), self.assertRaises(ValueError):
                m.section(self.elf, sym)
            changed = copy.deepcopy(self.elf)
            changed.symbols[0]['index'] = index
            with self.assertRaises(ValueError):
                m.validate_sections(changed)

    def test_extended_numbering(self):
        for offset, value in ((48, 0), (48, 0xff00), (50, 0xffff), (44, 0xffff)):
            changed = copy.deepcopy(self.elf)
            raw = bytearray(changed.raw)
            struct.pack_into('<H', raw, offset, value)
            changed.raw = bytes(raw)
            with self.subTest(offset=offset, value=value), self.assertRaises(ValueError):
                m.validate_sections(changed)

    def test_mapping_requires_local_notype(self):
        normal = ('$x.1', 0, 0, 0, 0, 'SECTION:UND')
        self.assertIsNotNone(m.mapping_key(normal))
        for info in (0x02, 0x10, 0x12):
            fake = normal[:3] + (info,) + normal[4:]
            with self.subTest(info=info):
                self.assertIsNone(m.mapping_key(fake))
        self.assertIsNone(m.mapping_key(normal[:-1] + ('SPECIAL:UND',)))

    def test_misleading_names_are_not_classified_as_facts(self):
        # Exercise the actual output path with altered symbol attributes.
        old = copy.deepcopy(self.elf)
        new = copy.deepcopy(self.elf)
        for name, info, other, index in (
                ('state_byte', 0x00, 2, 0), ('state_byte', 0x10, 2, 1),
                ('state_byte', 0x10, 0, 0), ('state_leaf_a968_pic.c', 0x14, 0, 0xfff1),
                ('state_leaf_a968_pic.c', 0x04, 0, 1)):
            new.symbols.append(dict(name=name, value=0, size=0, info=info, other=other, index=index))
        old.symbols.append(dict(name='$x.901', value=123, size=0, info=2, other=0, index=1))
        new.symbols.append(dict(name='$x.902', value=123, size=0, info=2, other=0, index=1))
        diagnosis = json.loads((HERE / 'diagnosis.json').read_text(encoding='utf-8'))
        import hashlib
        digest = hashlib.sha256(old.raw).hexdigest()
        for item in diagnosis['modes'].values():
            item['baseline_sha256'] = item['aggregate_sha256'] = digest
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'diagnosis.json').write_text(json.dumps(diagnosis), encoding='utf-8')
            objects = iter((old, new, old, new))
            audit = dict(self.audit, ELF=lambda path: next(objects))
            out = io.StringIO()
            with patch.object(m, 'HERE', Path(tmp)), patch.object(m, 'load_dependencies', return_value=audit), contextlib.redirect_stdout(out):
                m.main()
        rows = json.loads(out.getvalue())['modes']['c']['symbols']
        mappings = [r for r in rows if r['name'] in ('$x.901', '$x.902')]
        self.assertEqual(len(mappings), 2)
        for row in mappings:
            self.assertEqual(row['classification'], 'unattributed_unpaired_mapping_symbol')
            self.assertIsNone(row['paired_symbol'])
        fake = [r for r in rows if r['name'] in ('state_byte', 'state_leaf_a968_pic.c') and r['value'] == 0]
        self.assertGreaterEqual(len(fake), 5)
        for row in fake:
            if row['name'] == 'state_byte' and (row['binding'], row['section'], row['visibility']) != ('GLOBAL', 'SPECIAL:UND', 'HIDDEN'):
                self.assertEqual(row['classification'], 'unattributed')
            if row['name'] == 'state_leaf_a968_pic.c' and (row['binding'] != 'LOCAL' or row['section'] != 'SPECIAL:ABS'):
                self.assertEqual(row['classification'], 'unattributed')


if __name__ == '__main__':
    unittest.main()
