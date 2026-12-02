import importlib.util
import io
import contextlib
import hashlib
import json
import struct
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

spec = importlib.util.spec_from_file_location('bounded', Path(__file__).with_name('audit.py'))
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


class Mutations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns, cls.elf, cls.objects = a.load()
        cls.old = cls.objects['seven', 'candidate-aliases-c']
        cls.raw = cls.objects['eight', 'candidate-aliases-c']
        cls.snap = cls.ns['snapshot'](cls.raw, cls.elf)
        cls.r = next(r for r in cls.snap['relocations'] if r['owner'] == '.text.tsl9_events_139d6' and r['offset'] == 6)
        cls.sec = cls.snap['sections'][cls.r['section_index']]
        cls.pos = cls.sec['offset'] + 12 * cls.r['index']
        cls.policy = json.loads(Path(__file__).with_name('policy.json').read_text())['cases']['candidate-aliases-c']

    def rejects(self, b, reason):
        with self.assertRaises(ValueError) as caught:
            a.compare(self.ns, self.elf, self.old, bytes(b), self.policy)
        self.assertEqual(str(caught.exception), reason)

    def section_header(self, index):
        return struct.unpack_from('<I', self.raw, 32)[0] + index * 40

    def test_target_index(self):
        # Another existing named, unique target from the same linked table.
        r = next(r for r in self.snap['relocations'] if r['sh_link'] == self.r['sh_link'] and r['symbol_index'] != self.r['symbol_index'] and r['target']['name'] and r['target']['info'] >> 4)
        b = bytearray(self.raw)
        struct.pack_into('<I', b, self.pos + 4, (r['symbol_index'] << 8) | self.r['type'])
        self.rejects(b, 'nonleaf relocation projection mismatch')

    def test_owner_flags(self):
        b = bytearray(self.raw)
        p = self.section_header(self.r['sh_info']) + 8
        struct.pack_into('<I', b, p, struct.unpack_from('<I', b, p)[0] ^ 1)
        self.rejects(b, 'nonleaf relocation projection mismatch')

    def test_addend(self):
        b = bytearray(self.raw)
        struct.pack_into('<i', b, self.pos + 8, self.r['addend'] + 1)
        self.rejects(b, 'nonleaf relocation projection mismatch')

    def test_duplicate_site(self):
        b = bytearray(self.raw)
        b.extend(b'\0' * (-len(b) % 4))
        offset = len(b)
        b.extend(self.raw[self.sec['offset']:self.sec['offset'] + self.sec['size']])
        b.extend(self.raw[self.pos:self.pos + 12])
        struct.pack_into('<II', b, self.section_header(self.sec['index']) + 16, offset, self.sec['size'] + 12)
        site = (self.r['owner'], self.r['offset'], self.r['type'], self.r['addend'])
        self.rejects(b, 'duplicate relocation site: ' + repr(site))

    def test_duplicate_target(self):
        s = self.r['target']
        table = self.snap['sections'][s['table_index']]
        b = bytearray(self.raw)
        b.extend(b'\0' * (-len(b) % 4))
        offset = len(b)
        b.extend(self.raw[table['offset']:table['offset'] + table['size']])
        p = table['offset'] + 16 * s['symbol_index']
        b.extend(self.raw[p:p + 16])
        struct.pack_into('<II', b, self.section_header(table['index']) + 16, offset, table['size'] + 16)
        site = (self.r['owner'], self.r['offset'], self.r['type'], self.r['addend'])
        self.rejects(b, 'ambiguous target identity at %r: %r' % (site, [s['symbol_index'], table['size'] // 16]))

    def test_invalid_symtab_link(self):
        b = bytearray(self.raw)
        struct.pack_into('<I', b, self.section_header(self.sec['index']) + 24, 0)
        self.rejects(b, 'invalid RELA links or size')

    def test_rel_unsupported(self):
        b = bytearray(self.raw)
        struct.pack_into('<I', b, self.section_header(self.sec['index']) + 4, 9)
        self.rejects(b, 'unsupported REL or symbol table form')

    def test_special_index(self):
        b = bytearray(self.raw)
        s = self.r['target']
        table = self.snap['sections'][s['table_index']]
        struct.pack_into('<H', b, table['offset'] + 16*s['symbol_index'] + 14, 0xfff1)
        self.rejects(b, 'unsupported special symbol index')

    def test_multiple_symbol_tables(self):
        b = bytearray(self.raw)
        struct.pack_into('<I', b, self.section_header(self.sec['index']) + 4, 2)
        self.rejects(b, 'expected exactly one symbol table')

    def test_lo_anchor(self):
        r = next(r for r in self.snap['relocations'] if r['type'] == 24 and r['owner'] != a.TARGET)
        table = self.snap['sections'][r['target']['table_index']]
        b = bytearray(self.raw)
        p = table['offset'] + 16 * r['symbol_index'] + 4
        struct.pack_into('<I', b, p, r['target']['value'] + 1)
        site = (r['owner'], r['offset'], r['type'], r['addend'])
        self.rejects(b, 'PCREL HI pairing not unique at %r: 0' % (site,))

    def test_same_name_different_definition(self):
        s = self.r['target']
        table = self.snap['sections'][s['table_index']]
        b = bytearray(self.raw)
        b.extend(b'\0' * (-len(b) % 4))
        offset = len(b)
        b.extend(self.raw[table['offset']:table['offset'] + table['size']])
        p = table['offset'] + 16 * s['symbol_index']
        entry = bytearray(self.raw[p:p + 16])
        other = next(sec for sec in self.snap['sections'] if sec['index'] not in (0, s['shndx'])
                     and sec['type'] == 1 and sec['size'] > s['value'])
        struct.pack_into('<H', entry, 14, other['index'])
        b.extend(entry)
        struct.pack_into('<II', b, self.section_header(table['index']) + 16, offset, table['size'] + 16)
        struct.pack_into('<I', b, self.pos + 4, ((table['size'] // 16) << 8) | self.r['type'])
        mutated = self.ns['snapshot'](bytes(b), self.elf)
        target = next(r for r in mutated['relocations'] if r['section_index'] == self.r['section_index'] and r['index'] == self.r['index'])['target']
        self.assertEqual((target['name'], target['value']), (s['name'], s['value']))
        self.assertEqual(target['shndx'], other['index'])
        before, _ = a.project(self.ns, self.elf, self.raw)
        after, _ = a.project(self.ns, self.elf, bytes(b))
        self.assertEqual(len(before), len(after))
        self.assertNotEqual(before, after)
        self.rejects(b, 'nonleaf relocation projection mismatch')

    def permutation(self, x, y):
        table = self.snap['sections'][self.r['sh_link']]
        boundary = struct.unpack_from('<I', self.raw, self.section_header(table['index']) + 28)[0]
        self.assertNotIn(0, (x, y))
        self.assertEqual(x < boundary, y < boundary)
        symbols = {s['symbol_index']: s for s in self.snap['symbols'] if s['table_index'] == table['index']}
        self.assertEqual(symbols[x]['info'] >> 4, symbols[y]['info'] >> 4)
        b = bytearray(self.raw)
        px, py = table['offset'] + 16*x, table['offset'] + 16*y
        b[px:px+16], b[py:py+16] = b[py:py+16], b[px:px+16]
        for r in self.snap['relocations']:
            if r['sh_link'] == table['index'] and r['symbol_index'] in (x, y):
                p = self.snap['sections'][r['section_index']]['offset'] + 12*r['index'] + 4
                struct.pack_into('<I', b, p, ((y if r['symbol_index'] == x else x) << 8) | r['type'])
        start, size = self.sec['offset'], self.sec['size']
        entries = [b[p:p+12] for p in range(start, start + size, 12)]
        b[start:start+size] = b''.join(reversed(entries))
        changed = self.ns['snapshot'](bytes(b), self.elf)
        old_relax = sorted((r['owner'], r['offset'], r['addend'], r['symbol_index']) for r in self.snap['relocations'] if r['type'] == 51)
        new_relax = sorted((r['owner'], r['offset'], r['addend'], r['symbol_index']) for r in changed['relocations'] if r['type'] == 51)
        self.assertTrue(old_relax)
        self.assertTrue(all(r[3] == 0 for r in old_relax))
        self.assertEqual(old_relax, new_relax)
        before, bi = a.project(self.ns, self.elf, self.raw)
        after, ai = a.project(self.ns, self.elf, bytes(b))
        self.assertEqual(before, after)
        self.assertEqual(len(before), len(bi))
        self.assertEqual(len(after), len(ai))
        self.assertEqual(len(before), sum(r['owner'] != a.TARGET for r in self.snap['relocations']))
        self.assertNotEqual(bi, ai)
        a.compare(self.ns, self.elf, self.raw, bytes(b), {'counts': [len(before)] * 2})
        return changed, before, after

    def test_global_permutation(self):
        x = self.r['symbol_index']
        y = next(s['symbol_index'] for s in self.snap['symbols'] if s['table_index'] == self.r['sh_link']
                 and s['symbol_index'] != x and s['info'] >> 4 == self.r['target']['info'] >> 4)
        self.permutation(x, y)

    def test_local_lo_permutation(self):
        lo = next(r for r in self.snap['relocations'] if r['type'] == 24 and r['owner'] != a.TARGET
                  and r['target']['info'] >> 4 == 0 and r['symbol_index'] != 0)
        x = lo['symbol_index']
        y = next(s['symbol_index'] for s in self.snap['symbols'] if s['table_index'] == lo['sh_link']
                 and s['symbol_index'] not in (0, x) and s['info'] >> 4 == 0)
        hi = next(r for r in self.snap['relocations'] if r['sh_info'] == lo['sh_info']
                  and r['offset'] == lo['target']['value'] and r['type'] in (20, 21, 23))
        changed, before, after = self.permutation(x, y)
        moved = next(r for r in changed['relocations'] if r['owner'] == lo['owner'] and r['offset'] == lo['offset'] and r['type'] == lo['type'])
        self.assertEqual(moved['symbol_index'], y)
        key = self.ns['keys'].__globals__['target_key']
        entry = next(v for v in after if v[0][0] == lo['owner'] and v[1] == (lo['offset'], lo['type'], lo['addend']))
        self.assertEqual(entry[2], ('pcrel-lo', key(lo['target']), hi['type'], hi['addend'], key(hi['target'])))
        self.assertIn(entry, before)

    def test_lo_cross_owner(self):
        r = next(r for r in self.snap['relocations'] if r['type'] == 24 and r['owner'] != a.TARGET)
        table = self.snap['sections'][r['target']['table_index']]
        b = bytearray(self.raw)
        other = next(s['index'] for s in self.snap['sections'] if s['index'] not in (0, r['sh_info']))
        struct.pack_into('<H', b, table['offset'] + 16*r['symbol_index'] + 14, other)
        site = (r['owner'], r['offset'], r['type'], r['addend'])
        self.rejects(b, 'LO label owner mismatch: ' + repr(site))

    def test_hi_target_change_changes_lo_projection(self):
        lo = next(r for r in self.snap['relocations'] if r['type'] == 24 and r['owner'] != a.TARGET)
        hi = next(r for r in self.snap['relocations'] if r['sh_info'] == lo['sh_info']
                  and r['offset'] == lo['target']['value'] and r['type'] in (20, 21, 23))
        replacement = next(r for r in self.snap['relocations'] if r['sh_link'] == hi['sh_link']
                           and r['symbol_index'] != hi['symbol_index'] and r['target']['name']
                           and r['target']['info'] >> 4 and r['owner'] != a.TARGET)
        b = bytearray(self.raw)
        p = self.snap['sections'][hi['section_index']]['offset'] + 12*hi['index'] + 4
        struct.pack_into('<I', b, p, (replacement['symbol_index'] << 8) | hi['type'])
        before, _ = a.project(self.ns, self.elf, self.raw)
        after, _ = a.project(self.ns, self.elf, bytes(b))
        old_lo = next(v for v in before if v[0][0] == lo['owner'] and v[1] == (lo['offset'], lo['type'], lo['addend']))
        new_lo = next(v for v in after if v[0][0] == lo['owner'] and v[1] == (lo['offset'], lo['type'], lo['addend']))
        key = self.ns['keys'].__globals__['target_key']
        self.assertEqual(new_lo[2], ('pcrel-lo', key(lo['target']), hi['type'], hi['addend'], key(replacement['target'])))
        self.assertNotEqual(old_lo, new_lo)
        self.assertEqual(len(before), len(after))
        self.rejects(b, 'nonleaf relocation projection mismatch')

    def test_main_controlled_policy_rejections(self):
        policy = json.loads(Path(__file__).with_name('policy.json').read_text(encoding='utf-8'))
        prior = json.loads((a.ROOT / policy['prior_artifact']).read_bytes())
        name = next(iter(policy['cases']))
        for kind in ('count', 'digest', 'bool_collision'):
            with self.subTest(kind=kind):
                p = json.loads(json.dumps(policy))
                artifact = json.loads(json.dumps(prior))
                expected = p['cases'][name]
                if kind == 'count':
                    expected['counts'][0] += 1
                elif kind == 'digest':
                    expected['delta_sha256'] = '0' * 64
                else:
                    artifact['cases'][name]['counts']['relocations_non_10408'] = [1, 0]
                    expected['counts'] = [True, False]
                    self.assertEqual(artifact['cases'][name]['counts']['relocations_non_10408'], expected['counts'])
                raw = json.dumps(artifact).encode()
                p['prior_sha256'] = hashlib.sha256(raw).hexdigest()
                with patch.object(Path, 'read_text', return_value=json.dumps(p)), patch.object(Path, 'read_bytes', return_value=raw), patch.object(a, 'load', return_value=(self.ns, self.elf, self.objects)), patch.object(a, 'compare') as compare, contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(a.main(), 1)
                report = json.loads(output.getvalue())
                self.assertEqual(report['error'], 'prior policy mismatch: ' + name)
                self.assertFalse(report['overall'])
                self.assertFalse(report['bounded_projection_passed'])
                compare.assert_not_called()

    def test_real_main_bounded_positive(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(a.main(), 1)
        report = json.loads(output.getvalue())
        self.assertFalse(report['overall'])
        self.assertTrue(report['bounded_projection_passed'], report.get('error'))
        expected = {'candidate-aliases-c': 5310, 'candidate-aliases-cpp': 5333,
                    'unplaced-c': 5310, 'unplaced-cpp': 5333}
        self.assertEqual(set(report['cases']), set(expected))
        for name, count in expected.items():
            self.assertEqual(report['cases'][name]['count'], count)
        self.assertEqual(report['python_optimize'], sys.flags.optimize)

    def test_pin_separate(self):
        read = Path.read_bytes
        def altered(path):
            data = read(path)
            if path.name == 'NOT-FLASHABLE-candidate-aliases-c.o' and 'run-work-01' in str(path):
                return data + b'x'
            return data
        with patch.object(Path, 'read_bytes', altered):
            with self.assertRaises(ValueError) as caught:
                a.load()
            self.assertEqual(str(caught.exception), 'input identity mismatch: eight/candidate-aliases-c')


if __name__ == '__main__':
    unittest.main()
