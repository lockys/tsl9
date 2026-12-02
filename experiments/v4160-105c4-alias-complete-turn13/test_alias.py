import contextlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('observe', Path(__file__).with_name('observe.py'))
o = importlib.util.module_from_spec(spec)
spec.loader.exec_module(o)


@unittest.skipUnless(all(p.exists() for p in (o.CLANG, o.HEADER, o.SOURCE, o.RECEIPT)), 'pinned compiler inputs unavailable')
class ActualObjects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        root = Path(cls.temp.name)
        inc = root / 'include'
        inc.mkdir()
        (inc / 'stdint.h').write_bytes(o.HEADER.read_bytes())
        source = o.SOURCE.read_bytes()
        receipt = json.loads(o.RECEIPT.read_bytes())
        cls.objects = {}
        for mode in ('c', 'cpp'):
            cls.objects[mode] = []
            for variant, content in (('original', source), ('split', o.split_source(source)[0])):
                src = root / (variant + '.c')
                obj = root / (mode + variant + '.o')
                src.write_bytes(content)
                subprocess.run([str(o.CLANG), *receipt['modes'][mode]['commands'][0]['argv'][1:-9], '-nostdinc', '-isystem', str(inc), '-c', str(src), '-o', str(obj)], check=True, capture_output=True)
                cls.objects[mode].append(obj.read_bytes())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_actual_and_section_mutations(self):
        for mode, (original, split) in self.objects.items():
            with self.subTest(mode=mode):
                result = o.target_alias_observation(original, split)
                self.assertEqual(result['status'], 'passed')
                section = result['original']['target_section']
                raw = original[section['sh_offset']:section['sh_offset'] + section['sh_size']]
                self.assertEqual(result['original']['target_raw_hex'], raw.hex())
                self.assertEqual(result['original']['target_raw_sha256'], o.digest(raw))
                for side, data, mode_name in (('original', original, 'def'), ('split', split, 'undef')):
                    parsed = o.parse(data, mode_name)
                    observed = result[side]
                    members = [s for s in parsed['symbols'] if observed['target_section_index'] is not None and s['st_shndx'] == observed['target_section_index']]
                    self.assertEqual([r['symbol']['index'] for r in observed['target_section_members']], [s['index'] for s in members])
                    indices = {s['index'] for s in members} | {parsed['target']['index']}
                    self.assertEqual(observed['incoming_relocations'], [r for r in parsed['all_relocs'] if r['provenance']['symbol_index'] in indices])
                p = o.parse(original, 'def')
                offset = p['section_offset'] + result['original']['target_section_index'] * 40
                for field, value in ((4, 8), (8, 2), (20, 13), (32, 1)):
                    data = bytearray(original)
                    struct.pack_into('<I', data, offset + field, value)
                    observed = o.target_alias_observation(bytes(data), split)
                    self.assertIn('original: target section structure', observed['errors'])
                    self.assertTrue(observed['original']['target_section_members'])

    def test_target_negative_matrix(self):
        for mode, pair in self.objects.items():
            original, split = pair
            for side, data in (('original', original), ('split', split)):
                p = o.parse(data, 'def' if side == 'original' else 'undef')
                target = p['target']
                for field, offset, fmt, value in (
                    ('binding', 12, '<B', (target['st_info'] & 15) | 0x20),
                    ('type', 12, '<B', (target['st_info'] & 0xf0) | 1),
                    ('other', 13, '<B', 4), ('size', 8, '<I', 1),
                    ('value', 4, '<I', 1),
                ):
                    with self.subTest(mode=mode, side=side, field=field):
                        changed = bytearray(data)
                        struct.pack_into(fmt, changed, target['entry_offset'] + offset, value)
                        result = o.target_alias_observation(bytes(changed) if side == 'original' else original,
                                                            bytes(changed) if side == 'split' else split)
                        self.assertEqual(result['errors'], [side + ': target symbol fields'])
                other = next(r for r in p['all_relocs'] if r['provenance']['symbol_index'] != target['index'])
                changed = bytearray(data)
                pos = other['raw']['relocation']['entry_offset']
                info = struct.unpack_from('<I', changed, pos + 4)[0]
                struct.pack_into('<I', changed, pos + 4, (target['index'] << 8) | (info & 255))
                result = o.target_alias_observation(bytes(changed) if side == 'original' else original,
                                                    bytes(changed) if side == 'split' else split)
                self.assertEqual(result['errors'], [side + ': target incoming relocations'])
                # Append a duplicate to a relocated copy of the entire RELA section.
                ref = next(r for r in p['all_relocs'] if r['provenance']['symbol_index'] == target['index'])
                rh = ref['raw']['relocation_section']
                changed = bytearray(data)
                new_offset = len(changed)
                changed.extend(data[rh['sh_offset']:rh['sh_offset'] + rh['sh_size']])
                pos = ref['raw']['relocation']['entry_offset']
                changed.extend(data[pos:pos + 12])
                struct.pack_into('<II', changed, rh['header_offset'] + 16, new_offset, rh['sh_size'] + 12)
                parsed = o.parse(bytes(changed), 'def' if side == 'original' else 'undef')
                self.assertEqual(len(parsed['all_relocs']), len(p['all_relocs']) + 1)
                result = o.target_alias_observation(bytes(changed) if side == 'original' else original,
                                                    bytes(changed) if side == 'split' else split)
                self.assertEqual(result['errors'], [side + ': target incoming relocations'])
                self.assertNotEqual(o.digest(changed), o.digest(data))
                self.assertEqual(len(result[side]['incoming_relocations']), len(o.target_alias_observation(original, split)[side]['incoming_relocations']) + 1)
                # Repoint an existing target reference at a different symbol, preserving type.
                changed = bytearray(data)
                pos = ref['raw']['relocation']['entry_offset']
                info = struct.unpack_from('<I', changed, pos + 4)[0]
                struct.pack_into('<I', changed, pos + 4, (other['provenance']['symbol_index'] << 8) | (info & 255))
                result = o.target_alias_observation(bytes(changed) if side == 'original' else original,
                                                    bytes(changed) if side == 'split' else split)
                self.assertEqual(result['errors'], [side + ': target incoming relocations'])
                self.assertNotEqual(o.digest(changed), o.digest(data))
            p = o.parse(original, 'def')
            member = next(s for s in p['symbols'] if s['st_shndx'] == p['target']['st_shndx'] and s['index'] != p['target']['index'])
            changed = bytearray(original)
            struct.pack_into('<I', changed, member['entry_offset'] + 4, 2)
            self.assertEqual(o.target_alias_observation(bytes(changed), split)['errors'], ['original: mapping st_value'])
            # Append a global NOTYPE symbol, without moving any existing index or mapping.
            symindex = next(i for i, s in enumerate(p['sections']) if s[1] == 2)
            symtab = p['sections'][symindex]
            strings = p['sections'][symtab[6]]
            changed = bytearray(original)
            string_offset = len(changed)
            changed.extend(original[strings[4]:strings[4] + strings[5]] + b'test_named_alias\0')
            table_offset = len(changed)
            changed.extend(original[symtab[4]:symtab[4] + symtab[5]])
            changed.extend(struct.pack('<IIIBBH', strings[5], p['target']['st_value'] + 2,
                                       0, 0x10, 0, p['target']['st_shndx']))
            struct.pack_into('<II', changed, p['section_offset'] + symtab[6] * 40 + 16,
                             string_offset, strings[5] + len(b'test_named_alias\0'))
            struct.pack_into('<II', changed, p['section_offset'] + symindex * 40 + 16,
                             table_offset, symtab[5] + 16)
            parsed = o.parse(bytes(changed), 'def')
            self.assertEqual(parsed['sections'][symindex][7], symtab[7])
            self.assertEqual(len(parsed['symbols']), len(p['symbols']) + 1)
            self.assertEqual([{k: v for k, v in s.items() if k != 'entry_offset'} for s in parsed['symbols'][:-1]],
                             [{k: v for k, v in s.items() if k != 'entry_offset'} for s in p['symbols']])
            self.assertEqual(parsed['symbols'][-1]['name'], 'test_named_alias')
            self.assertEqual(parsed['symbols'][-1]['st_value'], p['target']['st_value'] + 2)
            self.assertEqual([(r['canonical'], r['provenance']['symbol_index']) for r in parsed['all_relocs']],
                             [(r['canonical'], r['provenance']['symbol_index']) for r in p['all_relocs']])
            self.assertNotEqual(o.digest(changed), o.digest(original))
            result = o.target_alias_observation(bytes(changed), split)
            self.assertEqual(result['errors'], ['original: non-mapping target section member',
                                                'original: mapping st_info', 'original: mapping st_value',
                                                'original: mapping count'])

            # Append a complete section table and a genuinely new split section.
            p = o.parse(split, 'undef')
            hdr = struct.unpack_from('<16sHHIIIIIHHHHHH', split)
            names = p['sections'][hdr[13]]
            changed = bytearray(split)
            offset = len(changed)
            changed.extend(split[names[4]:names[4] + names[5]] + o.TSEC.encode('ascii') + b'\0')
            table_offset = (len(changed) + 3) & ~3
            changed.extend(b'\0' * (table_offset - len(changed)))
            changed.extend(split[p['section_offset']:p['section_offset'] + hdr[12] * 40])
            struct.pack_into('<II', changed, table_offset + hdr[13] * 40 + 16,
                             offset, names[5] + len(o.TSEC) + 1)
            changed.extend(struct.pack('<10I', names[5], 1, 6, 0, 0, 0, 0, 0, 2, 0))
            struct.pack_into('<I', changed, 32, table_offset)
            struct.pack_into('<H', changed, 48, hdr[12] + 1)
            parsed = o.parse(bytes(changed), 'undef')
            self.assertGreater(len(changed), len(split))
            self.assertNotEqual(o.digest(changed), o.digest(split))
            self.assertEqual(len(parsed['sections']), len(p['sections']) + 1)
            self.assertEqual(parsed['section_names'][:-1], p['section_names'])
            for i, section in enumerate(p['sections']):
                if i != hdr[13]:
                    self.assertEqual(parsed['sections'][i], section)
                else:
                    self.assertEqual(parsed['sections'][i][:4] + parsed['sections'][i][6:], section[:4] + section[6:])
                    self.assertEqual(changed[offset:offset + names[5]], split[names[4]:names[4] + names[5]])
            self.assertEqual(parsed['section_names'][-1], o.TSEC)
            result = o.target_alias_observation(original, bytes(changed))
            self.assertEqual(result['errors'], ['split: target section presence'])

    def test_unapproved_even_for_valid_inputs(self):
        stdout = io.StringIO()
        with mock.patch('sys.argv', ['observe.py']), contextlib.redirect_stdout(stdout):
            self.assertEqual(o.main(), 1)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result['pre'], result['post'])
        self.assertEqual(result['target_alias_status'], 'unapproved')
        self.assertFalse(result['passed'])
        for mode in ('c', 'cpp'):
            local = result['modes'][mode]['target_alias_observation']
            self.assertFalse(local['passed'])
            self.assertEqual(local['status'], 'unapproved')
            self.assertTrue(local['raw_observation']['passed'])

    def test_posthash_failure_does_not_leak(self):
        read = Path.read_bytes
        calls = 0
        def modified(path):
            nonlocal calls
            data = read(path)
            if path == o.SOURCE:
                calls += 1
                if calls == 2:
                    return data + b'changed'
            return data
        stdout = io.StringIO()
        with mock.patch.object(Path, 'read_bytes', modified), mock.patch('sys.argv', ['observe.py']), contextlib.redirect_stdout(stdout):
            self.assertEqual(o.main(), 1)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result['error'], 'input changed during observation')
        self.assertEqual(result['modes'], {})
        self.assertEqual(result['target_alias_status'], 'unapproved')
        self.assertFalse(result['passed'])

    def test_existing_mutations(self):
        for original, split in self.objects.values():
            mutations = o.target_alias_mutations(original, split)
            self.assertEqual(len(mutations), 12)
            by_name = {case['mutation']: case for case in mutations}
            for name, errors in (
                ('mapping_type', ['original: mapping st_info']),
                ('mapping_other', ['original: mapping st_other']),
                ('mapping_size', ['original: mapping st_size']),
                ('mapping_value', ['original: mapping st_value']),
                ('mapping_binding', ['original: mapping st_info', 'original: mapping count', 'original: target incoming relocations']),
                ('repoint_to_mapping', ['original: target incoming relocations']),
            ):
                case = by_name[name]
                self.assertEqual(case['actual']['errors'], errors)
                self.assertEqual(case['actual']['status'], 'guard_failed')
                self.assertNotEqual(case['mutated_sha256'], o.digest(original))
                self.assertTrue(case['raw_symtab'])


if __name__ == '__main__':
    unittest.main()
