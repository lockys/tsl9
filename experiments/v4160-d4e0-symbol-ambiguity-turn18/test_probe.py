import importlib.util
from collections import Counter
from pathlib import Path
import struct
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('probe', Path(__file__).with_name('probe.py'))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def raw_inventory(data):
    """Independent ELF32 section, symbol and RELA reader for fresh objects."""
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    headers = [struct.unpack_from('<10I', data, h[6] + 40*i) for i in range(h[12])]
    def content(s):
        return data[s[4]:s[4]+s[5]]
    def string(table, offset):
        return table[offset:table.index(b'\0', offset)].decode('latin-1')
    names = content(headers[h[13]])
    section_names = [string(names, s[0]) for s in headers]
    tabs = [(i, s) for i, s in enumerate(headers) if s[1] == 2]
    if len(tabs) != 1:
        raise ValueError('expected one symtab')
    tab_index, tab = tabs[0]
    strings = content(headers[tab[6]])
    incoming = Counter()
    for s in headers:
        if s[1] == 4:
            if s[6] != tab_index or s[9] != 12 or s[5] % 12:
                raise ValueError('invalid RELA')
            for off in range(s[4], s[4]+s[5], 12):
                incoming[struct.unpack_from('<III', data, off)[1] >> 8] += 1
    rows = []
    for i in range(tab[5] // 16):
        raw = data[tab[4]+16*i:tab[4]+16*(i+1)]
        name, value, size, info, other, ndx = struct.unpack('<IIIBBH', raw)
        rows.append(dict(index=i, name=string(strings, name), st_name=name, value=value,
                         size=size, info=info, other=other, shndx=ndx, raw_hex=raw.hex(),
                         section_name=section_names[ndx] if 0 < ndx < len(headers) else None,
                         binding=info >> 4, type=info & 15, incoming_relocations=incoming[i]))
    return rows


def inventory_with_relocations(data, inventory):
    """Expand the probe inventory with per-index RELA counts, including sectionless symbols."""
    incoming = Counter()
    for header in inventory['section_headers']:
        if header[1] == 4 and header[6] == inventory['section_index']:
            for offset in range(header[4], header[4] + header[5], header[9]):
                incoming[struct.unpack_from('<I', data, offset + 4)[0] >> 8] += 1
    return [dict(entry, binding=entry['info'] >> 4, type=entry['info'] & 15,
                 incoming_relocations=incoming[entry['index']])
            for entry in inventory['entries']]


class FreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.objects = {}
        real = probe.subprocess.run
        def capture(args, **kwargs):
            result = real(args, **kwargs)
            if result.returncode == 0 and '-c' in args:
                path = Path(args[args.index('-o') + 1])
                cls.objects[path.name] = path.read_bytes()
            return result
        with mock.patch.object(probe.subprocess, 'run', side_effect=capture):
            cls.result = probe.run()

    def test_fresh_modes_and_controls(self):
        result = self.result
        self.assertNotIn('error', result)
        self.assertTrue(result['section_checks_passed'])
        for flag in ('passed', 'local_checks_passed', 'classification_checks_passed'):
            self.assertFalse(result[flag])
        self.assertIn('unapproved', result['classification_scope'])
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                obs = result['modes'][mode]['ambiguity_observation']
                self.assertTrue(obs['expected_mapping_found'])
                self.assertEqual(set(obs['controls']), {'size', 'at0', 'at2', 'duplicate_mapping'})
                for side in ('original', 'split'):
                    data = self.objects[mode+side+'.o']
                    raw = raw_inventory(data)
                    all_actual = inventory_with_relocations(data, probe.symtab_inventory(data))
                    self.assertEqual(len(all_actual), len(raw))
                    for got, want in zip(all_actual, raw):
                        with self.subTest(side=side, index=want['index']):
                            self.assertEqual({k: got[k] for k in want}, want)
                    if side == 'split':
                        self.assertTrue(any(e['section_name'] is None for e in raw))
                    expected = [e for e in raw if e['section_name'] == probe.SECTION]
                    actual = obs['target_section_symbols'][side]
                    self.assertEqual(len(actual), len(expected))
                    for got, want in zip(actual, expected):
                        self.assertEqual({k: got[k] for k in want}, want)
                targets = obs['target_section_symbols']['original']
                self.assertTrue(any(e['name'] == '$x.29' for e in targets))
                self.assertTrue(any(e['name'] == 'tsl9_state_leaf_entry_d4e0' for e in targets))
        for value in result['inputs'].values():
            self.assertEqual(value['before'], value['after'])

    def test_mutation_accounting(self):
        def unclassified(rows):
            return {(side, row[side]['index']) for row in rows if row['classification'] == 'unclassified'
                    for side in ('original', 'split') if row[side] is not None}
        for mode in ('c', 'cpp'):
            original, split = (self.objects[mode+s+'.o'] for s in ('original', 'split'))
            a, b = probe.symtab_inventory(original), probe.symtab_inventory(split)
            baseline = probe.classify_symbols(a, b)['rows']
            base = unclassified(baseline)
            target = next(e for e in a['entries'] if e['name'] == 'tsl9_state_leaf_entry_d4e0')
            mapping = next(r for r in baseline if r['classification'] == 'local_mapping_renumbering')
            cases = []
            for label, value, size in [('size', 0, 10), ('at0', 0, 0), ('at2', 2, 0)]:
                record = bytearray.fromhex(target['raw_hex'])
                struct.pack_into('<II', record, 4, value, size)
                data = probe.append_symbol(original, record, 'turn18_alias_' + label)
                cases.append((label, data, split, base | {('original', len(raw_inventory(data))-1)}, bytes(record)))
            data = probe.append_symbol(split, bytes.fromhex(mapping['split']['raw_hex']))
            cases.append(('duplicate_mapping', original, data, base | {('original', mapping['original']['index']),
                         ('split', mapping['split']['index']), ('split', len(raw_inventory(data))-1)}, None))
            for label, left_data, right_data, expected, record in cases:
                with self.subTest(mode=mode, mutation=label):
                    left, right = probe.symtab_inventory(left_data), probe.symtab_inventory(right_data)
                    rows = probe.classify_symbols(left, right)['rows']
                    self.assertEqual(unclassified(rows), expected)
                    for side, data, inventory in (('original', left_data, left), ('split', right_data, right)):
                        observed = [r[side] for r in rows if r[side] is not None]
                        expected_raw = raw_inventory(data)
                        self.assertEqual(Counter(e['index'] for e in observed),
                                         Counter(e['index'] for e in expected_raw))
                        counts = {e['index']: e['incoming_relocations']
                                  for e in inventory_with_relocations(data, inventory)}
                        for entry in observed:
                            want = expected_raw[entry['index']]
                            got = dict(entry, binding=entry['info'] >> 4, type=entry['info'] & 15,
                                       incoming_relocations=counts[entry['index']])
                            with self.subTest(side=side, index=entry['index']):
                                self.assertEqual({k: got[k] for k in want}, want)
                    added = left['entries'][-1] if record is not None else right['entries'][-1]
                    if record is not None:
                        self.assertEqual(bytes.fromhex(added['raw_hex'])[4:], record[4:])
                        self.assertEqual(added['name'], 'turn18_alias_' + label)
                    else:
                        self.assertEqual(added['raw_hex'], mapping['split']['raw_hex'])
                    row = next(r for r in rows if r['classification'] == 'unclassified' and
                               r['original' if record is not None else 'split'] == added)
                    self.assertIsNone(row['split' if record is not None else 'original'])

    def test_foreign_dependency_rejected(self):
        result = probe.run(foreign=True)
        self.assertIn('error', result)
        self.assertFalse(result['passed'])
        self.assertEqual(result['modes'], {})
        self.assertNotIn('snapshot_after', result)

    def test_snapshot_posthash_failure_no_derived_leaks(self):
        real = Path.read_bytes
        def read(path):
            data = real(path)
            if path.name == 'split.c':
                return data + b'changed'
            return data
        with mock.patch.object(Path, 'read_bytes', read):
            result = probe.run()
        self.assertIn('snapshot posthash mismatch', result['error'])
        self.assertEqual(result['modes'], {})
        self.assertNotIn('snapshot_after', result)
        self.assertFalse(result['section_checks_passed'])

    def test_posthash_failure_no_derived_leaks(self):
        real = Path.read_bytes
        for dependency in probe.PATHS:
            calls = [0]
            def read(path):
                data = real(path)
                if path == probe.PATHS[dependency]:
                    calls[0] += 1
                    if calls[0] >= 2:
                        return data + b'changed'
                return data
            with self.subTest(dependency=dependency), mock.patch.object(Path, 'read_bytes', read):
                result = probe.run()
                self.assertIn('posthash mismatch', result['error'])
                self.assertEqual(result['modes'], {})
                self.assertNotIn('snapshot_after', result)
                for flag in ('passed', 'local_checks_passed', 'section_checks_passed', 'classification_checks_passed'):
                    self.assertFalse(result[flag])


if __name__ == '__main__':
    unittest.main()
