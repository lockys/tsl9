import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('observe', HERE / 'observe.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def execute(scenario):
    read = Path.read_bytes
    source_reads = 0
    changed = []
    def intercepted(path):
        nonlocal source_reads
        data = read(path)
        if path == m.SOURCE:
            source_reads += 1
            if scenario == 'posthash' and source_reads == 2:
                return data + b'x'
        if path.name == 'c-original.o' and scenario == 'alias' and not changed:
            parsed = m.parse(data, 'def')
            alias = next(s for s in parsed['symbols'] if s['name'] and s['name'] != m.SYMBOL and s['binding'] == 1 and s['kind'][0] == 'section')
            buf = bytearray(data)
            struct.pack_into('<I', buf, alias['entry_offset'] + 4, 0)
            struct.pack_into('<H', buf, alias['entry_offset'] + 14, parsed['target']['section_index'])
            changed.append(True)
            return bytes(buf)
        if path.name == 'c-split.o' and not changed and scenario not in ('normal', 'posthash', 'alias'):
            parsed = m.parse(data, 'undef')
            buf = bytearray(data)
            if scenario == 'caller':
                sec = parsed['sections'][parsed['section_names'].index(m.A)]
                buf[sec[4] + sec[5] - 1] ^= 1
            else:
                entry = next(x for x in parsed['all_relocs'] if x['canonical'][0] not in (m.A, m.B))
                pos = entry['provenance']['entry_offset']
                if scenario in ('section_size', 'section_flags', 'section_align'):
                    si = entry['provenance']['target_section_index']
                    header = parsed['section_offset'] + si * 40
                    sec = parsed['sections'][si]
                    field, value = {'section_size': (20, sec[5] + 1), 'section_flags': (8, sec[2] ^ 1), 'section_align': (32, sec[8] * 2 or 1)}[scenario]
                    struct.pack_into('<I', buf, header + field, value)
                elif scenario == 'symbol_size':
                    sym = parsed['symbols'][entry['provenance']['symbol_index']]
                    struct.pack_into('<I', buf, sym['entry_offset'] + 8, sym['size'] ^ 1)
                elif scenario in ('unknown', 'unknown_oob'):
                    buf[pos + 4] = 255
                    if scenario == 'unknown_oob':
                        sec = parsed['sections'][entry['provenance']['target_section_index']]
                        struct.pack_into('<I', buf, pos, sec[5])
                else:
                    ri = entry['provenance']['rela_section_index']
                    section = parsed['sections'][ri]
                    new_offset = len(buf)
                    buf.extend(data[section[4]:section[4] + section[5]])
                    buf.extend(struct.pack('<IIi', 0, len(parsed['symbols']) << 8, 0))
                    header = parsed['section_offset'] + ri * 40
                    struct.pack_into('<II', buf, header + 16, new_offset, section[5] + 12)
            changed.append(True)
            return bytes(buf)
        return data
    with patch.object(Path, 'read_bytes', intercepted):
        result = m.run_split()
    if scenario not in ('normal', 'posthash') and not changed:
        raise AssertionError('fresh object was not mutated')
    return result


class Observations(unittest.TestCase):
    def test_caller_mismatch_preserves_raw(self):
        r = execute('caller')
        self.assertFalse(r['passed'])
        self.assertFalse(r['actual_split_caller_reloc_checks_passed'])
        self.assertFalse(r['symbol_check'])
        self.assertEqual(r['error'], 'caller checks failed: c: caller bytes mismatch')
        self.assertEqual(r['modes']['c']['symbol_guard'], {'status': 'passed', 'passed': True})
        self.assertEqual(r['modes']['c']['caller_relocations'], {'status': 'failed', 'passed': False, 'error': 'caller bytes mismatch'})
        self.assertTrue(r['modes']['c']['raw_relocations']['original'])
        self.assertTrue(r['modes']['c']['raw_relocations']['split'])
        self.assertTrue(r['modes']['cpp']['caller_relocations']['passed'])

    def test_fresh_alias_skips_caller(self):
        with patch.object(m, 'compare', wraps=m.compare) as compare, patch.object(m, 'caller_mutations', wraps=m.caller_mutations) as mutations:
            r = execute('alias')
        self.assertFalse(r['passed'])
        self.assertFalse(r['symbol_check'])
        self.assertFalse(r['actual_split_caller_reloc_checks_passed'])
        self.assertEqual(r['error'], 'symbol guard failed: c: target alias detected')
        self.assertEqual(r['modes']['c']['symbol_guard'], {'status': 'failed', 'passed': False, 'error': 'target alias detected'})
        self.assertEqual(r['modes']['c']['caller_relocations'], {'status': 'not_run', 'passed': False, 'error': 'symbol guard failed'})
        self.assertEqual(compare.call_count, 1)
        self.assertEqual(mutations.call_count, 2)
        self.assertEqual(r['modes']['cpp']['caller_relocations']['status'], 'passed')

    def test_caller_mutation_failure_is_independent(self):
        with patch.object(m, 'caller_mutations', side_effect=ValueError('mutation failure')):
            r = execute('normal')
        self.assertFalse(r['passed'])
        self.assertEqual(r['error'], 'caller checks failed: c: mutation failure; caller checks failed: cpp: mutation failure')
        for mode in ('c', 'cpp'):
            self.assertEqual(r['modes'][mode]['symbol_guard'], {'status': 'passed', 'passed': True})
            self.assertEqual(r['modes'][mode]['caller_relocations'], {'status': 'failed', 'passed': False, 'error': 'mutation failure'})

    def test_unknown_type(self):
        r = execute('unknown')
        self.assertFalse(r['passed'])
        self.assertTrue(r['actual_split_caller_reloc_checks_passed'])
        entries = [x for x in r['modes']['c']['raw_relocations']['split'] if x['canonical'][4] == 255]
        self.assertEqual(len(entries), 1)
        self.assertEqual((entries[0]['width'], entries[0]['width_validated']), (None, False))

    def test_fail_closed(self):
        for scenario, error in [('unknown_oob', 'RELA bounds'), ('extra', 'RELA bounds'), ('posthash', 'input changed during observation')]:
            with self.subTest(scenario=scenario):
                r = execute(scenario)
                self.assertFalse(r['passed'])
                self.assertFalse(r['actual_split_caller_reloc_checks_passed'])
                self.assertEqual(r['error'], error)
                self.assertEqual(r['modes'], {})
                self.assertNotIn('replacement', r)
                self.assertNotIn('prior_relocation_section_counts', r)

    def test_fresh_field_mutations(self):
        for scenario, field, error in [('section_size', 'sh_size', 'allocated sections differ'), ('section_flags', 'sh_flags', 'allocated sections differ'), ('section_align', 'sh_addralign', 'allocated sections differ'), ('symbol_size', 'st_size', 'symbol checks failed')]:
            with self.subTest(scenario=scenario):
                r = execute(scenario)
                self.assertFalse(r['passed'])
                self.assertFalse(r['all_relocation_checks_passed'])
                self.assertEqual(r.get('error'), error)
                self.assertFalse(r['symbol_check'])
                self.assertEqual(r['non_target_alloc_match'], scenario == 'symbol_size')
                raw = r['modes']['c']['raw_relocations']
                self.assertFalse(raw['raw_equal'])
                group = 'symbol' if scenario == 'symbol_size' else 'origin_section'
                self.assertTrue(any(x['record'][group][field] != y['record'][group][field] for x in raw['raw_original_only'] for y in raw['raw_split_only'] if x['record']['origin_section']['name'] == y['record']['origin_section']['name'] and x['record']['relocation']['r_offset'] == y['record']['relocation']['r_offset']))

    def test_cli_normal_optimized(self):
        for flags in ([], ['-O']):
            p = subprocess.run([sys.executable, *flags, '-B', str(HERE / 'observe.py')], capture_output=True, text=True, timeout=180)
            self.assertEqual(p.returncode, 1, p.stderr)
            r = json.loads(p.stdout)
            self.assertFalse(r['passed'])
            self.assertFalse(r['all_relocation_checks_passed'])
            self.assertTrue(r['actual_split_caller_reloc_checks_passed'], r.get('error'))
            self.assertFalse(r['symbol_check'])
            self.assertEqual(r['error'], 'symbol checks failed')
            for mode in ('c', 'cpp'):
                self.assertEqual(r['modes'][mode]['relocation_counts_match'], {'original': True, 'split': True})
                self.assertEqual(r['modes'][mode]['symbol_guard'], {'status': 'passed', 'passed': True})
                self.assertEqual(r['modes'][mode]['caller_relocations']['status'], 'passed')


if __name__ == '__main__':
    unittest.main()
