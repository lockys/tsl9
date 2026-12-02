import json
import subprocess
import sys
import unittest
from pathlib import Path
import guard


def expected_exclusion(side, cpp):
    # Observed offline from the eight pinned ELFs; aliases and unplaced agree.
    if side == 'six':
        index, name_offset, offset = (1740, 55872, 14520) if cpp else (1738, 55847, 14236)
        header = dict(address=0, alignment=2, entry_size=0, flags=6, index=index,
                      info=0, link=0, name=guard.OLD, name_offset=name_offset,
                      offset=offset, size=6, type=1)
        return dict(sections=[dict(header=header, bytes_hex='1385c10f8280')],
                    relocation_sections=[], relocations=[])
    index, name_offset, offset, rel_offset, sym_index = ((10868, 465686, 74030, 148676, 'dd') if cpp
                                                          else (10866, 465661, 73746, 148112, 'c7'))
    header = dict(address=0, alignment=2, entry_size=0, flags=6, index=index,
                  info=0, link=0, name=guard.NEW, name_offset=name_offset,
                  offset=offset, size=10, type=1)
    rel_header = dict(address=0, alignment=4, entry_size=12, flags=64, index=index + 1,
                      info=index, link=index + 81, name='.rela.leaf_d754',
                      name_offset=name_offset + 11, offset=rel_offset, size=48, type=4)
    witness = dict(binding=1, name='d754_witness', other=2, owner=None, section_index=0,
                   size=0, type=0, value=0, visibility=2)
    empty = dict(binding=0, name='', other=0, owner=None, section_index=0,
                 size=0, type=0, value=0, visibility=0)
    relocs = [dict(addend=0, offset=off, owner=guard.NEW, owner_index=index,
                   relocation_section='.rela.leaf_d754', relocation_section_index=index + 1,
                   symbol=symbol, type=typ)
              for off, typ, symbol in ((0, 26, witness), (0, 51, empty),
                                       (4, 27, witness), (4, 51, empty))]
    rel_bytes = ('000000001a' + sym_index + '4c0000000000000000003300000000000000'
                 '040000001b' + sym_index + '4c0000000000040000003300000000000000')
    return dict(sections=[dict(header=header, bytes_hex='37050000130505008280')],
                relocation_sections=[dict(header=rel_header, bytes_hex=rel_bytes)],
                relocations=relocs)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns, cls.data, cls.elf = guard.load()

    def snap(self, raw):
        return guard.snapshot(self.ns, self.elf, raw, diagnostic=True)

    def test_real_pairs_fail_closed_and_disclose(self):
        for variant in ('unplaced-c', 'unplaced-cpp', 'aliases-c', 'aliases-cpp'):
            with self.subTest(variant=variant):
                a, b = (self.snap(self.data[p + variant]) for p in ('six-', 'seven-'))
                result = guard.compare(self.ns, a, b)
                self.assertTrue(result['ambiguities_fail_closed']['six'])
                self.assertTrue(result['ambiguities_fail_closed']['seven'])
                self.assertTrue(result['nonleaf_alloc']['equal'])
                self.assertFalse(result['nonleaf_relocations']['equal'])
                for side, leaf in (('six', guard.OLD), ('seven', guard.NEW)):
                    excluded = result['excluded_leaf_not_approved'][side]
                    self.assertEqual(excluded, expected_exclusion(side, variant.endswith('cpp')))
                with self.assertRaisesRegex(ValueError, '^ambiguous relocation target: count='):
                    guard.snapshot(self.ns, self.elf, self.data['six-' + variant])

    def test_nonleaf_mutation_in_actual_six_seven_compare(self):
        a = self.snap(self.data['six-unplaced-c'])
        raw = self.data['seven-unplaced-c']
        e = self.elf(self.ns['MemoryFile'](raw))
        section = next(s for s in e.sections if s['flags'] & 2 and s['type'] != 8 and s['size'] and s['name'] != guard.NEW)
        changed = bytearray(raw)
        changed[section['offset']] ^= 1
        b = self.snap(bytes(changed))
        result = guard.compare(self.ns, a, b)
        diff = result['nonleaf_alloc']
        self.assertFalse(diff['equal'])
        self.assertIn(section['name'], [r['record']['name'] for r in diff['seven_only']])
        self.assertNotIn(guard.OLD, [r['record']['name'] for r in diff['six_only']])
        self.assertNotIn(guard.NEW, [r['record']['name'] for r in diff['seven_only']])
        self.assertEqual(result['excluded_leaf_not_approved']['six']['sections'][0]['header']['name'], guard.OLD)
        self.assertEqual(result['excluded_leaf_not_approved']['seven']['sections'][0]['header']['name'], guard.NEW)

    def test_relocation_section_identity_is_compared(self):
        raw = self.data['six-unplaced-c']
        original = self.snap(raw)
        e = self.elf(self.ns['MemoryFile'](raw))
        rs = next(s for s in e.sections if s['type'] in (4, 9) and s['size'] and e.sections[s['info']]['name'] != guard.OLD)
        class Renamed(self.elf):
            def __init__(self, f):
                super().__init__(f)
                self.sections[rs['index']]['name'] += '.mutated'
        mutated = guard.snapshot(self.ns, Renamed, raw, diagnostic=True)
        diff = guard.compare(self.ns, original, mutated)['nonleaf_relocations']
        self.assertFalse(diff['equal'])
        self.assertTrue(any(r['record']['relocation_section']['name'].endswith('.mutated') for r in diff['seven_only']))
        self.assertTrue(all(set(r['record']['relocation_section']) == {'name', 'type', 'link', 'info'} for r in diff['six_only']))

    def test_relocation_link_info_owner_mutations_are_compared(self):
        raw = self.data['six-unplaced-c']
        original = self.snap(raw)
        e = self.elf(self.ns['MemoryFile'](raw))
        rs = next(s for s in e.sections if s['type'] in (4, 9) and s['size']
                  and e.sections[s['info']]['name'] != guard.OLD)
        for field in ('link', 'info', 'owner'):
            with self.subTest(field=field):
                class Mutated(self.elf):
                    def __init__(self, f):
                        super().__init__(f)
                        if field == 'link':
                            self.sections[rs['index']]['link'] = 0
                        elif field == 'info':
                            self.sections[rs['index']]['info'] = 0
                ns = self.ns
                if field == 'owner':
                    def inventory(elf, data):
                        inv = self.ns['inventory'](elf, data)
                        next(r for r in inv['relocations'] if r['relocation_section_index'] == rs['index'])['owner'] = '.mutated-owner'
                        return inv
                    ns = dict(self.ns, inventory=inventory)
                mutated = guard.snapshot(ns, Mutated, raw, diagnostic=True)
                diff = guard.compare(self.ns, original, mutated)['nonleaf_relocations']
                self.assertFalse(diff['equal'])
                records = [r['record'] for r in diff['seven_only']]
                if field == 'owner':
                    self.assertTrue(any(r['owner'] == '.mutated-owner' for r in records))
                else:
                    self.assertTrue(any(r['relocation_section']['name'] == rs['name'] and
                                        r['relocation_section'][field] == 0 for r in records))

    def test_named_target_same_name_different_value_rejected(self):
        raw = self.data['six-unplaced-c']
        inv = self.ns['inventory'](self.elf, raw)
        target = next(r['symbol'] for r in inv['relocations'] if r['symbol']['name'])
        table = self.elf(self.ns['MemoryFile'](raw)).sections
        r = next(r for r in inv['relocations'] if r['symbol'] == target)
        duplicate = dict(target, table=table[table[r['relocation_section_index']]['link']]['name'])
        duplicate['value'] += 123
        original = dict(target, table=duplicate['table'])
        inv['symbols'], inv['relocations'] = [original, duplicate], [r]
        ns = dict(self.ns, inventory=lambda elf, raw: inv)
        with self.assertRaises(ValueError) as cm:
            guard.snapshot(ns, self.elf, raw)
        expected = ('ambiguous relocation target: count=2 owner=%s offset=%s type=%s target=%s' %
                    (r['owner'], r['offset'], r['type'], guard.key({k: v for k, v in original.items() if k != 'section_index'})))
        self.assertEqual(str(cm.exception), expected)

    def test_empty_local_identity_uses_section_context(self):
        raw = self.data['six-unplaced-cpp']
        inv = self.ns['inventory'](self.elf, raw)
        # Isolate one relocation and its symbol, plus an empty-name symbol in
        # another section. The latter must not collide with the target.
        r = next(r for r in inv['relocations'] if not r['symbol']['name'] and r['symbol']['binding'] == 0 and r['symbol']['owner'])
        table = self.elf(self.ns['MemoryFile'](raw)).sections
        t = dict(r['symbol'], table=table[table[r['relocation_section_index']]['link']]['name'])
        other = next(s for s in inv['symbols'] if not s['name'] and s['binding'] == 0 and s['owner'] and s['owner'] != t['owner'] and s['table'] == t['table'])
        inv['symbols'], inv['relocations'] = [t, other], [r]
        ns = dict(self.ns, inventory=lambda elf, raw: inv)
        guard.snapshot(ns, self.elf, raw)
        inv['symbols'].append(dict(t, value=t['value'] + 1))
        with self.assertRaisesRegex(ValueError, '^ambiguous relocation target: count=2 '):
            guard.snapshot(ns, self.elf, raw)

    def test_pin_rejects_mutation(self):
        raw = bytearray(self.data['seven-unplaced-c'])
        raw[-1] ^= 1
        with self.assertRaisesRegex(ValueError, '^input identity mismatch: seven-unplaced-c$'):
            self.ns['verify_identity']('seven-unplaced-c', bytes(raw))

    def test_entrypoint_exit_one(self):
        proc = subprocess.run([sys.executable] + ['-O'] * sys.flags.optimize + ['-B', str(Path(guard.__file__))], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        report = json.loads(proc.stdout)
        self.assertEqual(report['status'], 'INCOMPLETE-NOT-APPROVED')
        self.assertEqual(report['python_optimize'], sys.flags.optimize)
        self.assertEqual(len(report['cases']), 4)
        self.assertTrue(all(c['ambiguities_fail_closed']['six'] for c in report['cases'].values()))


if __name__ == '__main__':
    unittest.main()
