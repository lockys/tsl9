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


class DeltaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        read = Path.read_bytes
        cls.objects = {}
        def capture(path):
            data = read(path)
            if path.name in ('c-original.o', 'c-split.o', 'cpp-original.o', 'cpp-split.o'):
                cls.objects[path.name] = data
            return data
        with patch.object(Path, 'read_bytes', capture):
            cls.result = m.run_split()
        if len(cls.objects) != 4:
            raise AssertionError(cls.result.get('error'))

    def test_actual_and_mutations(self):
        for mode in ('c', 'cpp'):
            a, b = (self.objects[mode + '-' + x + '.o'] for x in ('original', 'split'))
            baseline = m.validate_local_delta(a, b)
            self.assertEqual((baseline['original_count'], baseline['split_count']), (115, 115))
            self.assertEqual([p['unique_pair'] for p in baseline['target_pairs']], [True, True])
            parsed = m.parse(b, 'undef')
            entry = next(x for x in parsed['all_relocs'] if x['canonical'][0] not in (m.A, m.B) and x['provenance']['symbol_index'] != 0 and x['canonical'][6] != m.SYMBOL)
            pos = entry['provenance']['entry_offset']
            for mutation in ('flags', 'section_type', 'type', 'addend', 'symbol_other', 'extra_target', 'target_other', 'target_size', 'target_section'):
                with self.subTest(mode=mode, mutation=mutation):
                    buf = bytearray(b)
                    expected = 'non-target relocation delta'
                    if mutation == 'flags':
                        header = entry['raw']['relocation_section']['header_offset']
                        struct.pack_into('<I', buf, header + 8, entry['raw']['relocation_section']['sh_flags'] ^ 1)
                    elif mutation == 'section_type':
                        header = entry['raw']['relocation_section']['header_offset']
                        struct.pack_into('<I', buf, header + 4, 1)
                        expected = 'RELA section type mismatch'
                    elif mutation == 'type':
                        buf[pos + 4] ^= 1
                    elif mutation == 'addend':
                        struct.pack_into('<i', buf, pos + 8, entry['canonical'][5] + 1)
                    elif mutation == 'symbol_other':
                        buf[parsed['symbols'][entry['provenance']['symbol_index']]['entry_offset'] + 13] ^= 4
                    elif mutation == 'extra_target':
                        target = next(x for x in parsed['all_relocs'] if x['canonical'][0] == m.A and x['canonical'][4] == 23)
                        ri = target['provenance']['rela_section_index']
                        sec = parsed['sections'][ri]
                        new = len(buf)
                        buf.extend(b[sec[4]:sec[4] + sec[5]])
                        p = target['provenance']['entry_offset']
                        buf.extend(b[p:p + 12])
                        struct.pack_into('<II', buf, parsed['section_offset'] + ri * 40 + 16, new, sec[5] + 12)
                        expected = 'target pairs mismatch'
                    else:
                        p = parsed['target']['entry_offset']
                        if mutation == 'target_other':
                            buf[p + 13] = 4
                        elif mutation == 'target_size':
                            struct.pack_into('<I', buf, p + 8, 1)
                        else:
                            struct.pack_into('<H', buf, p + 14, parsed['section_names'].index(m.A))
                        expected = 'target pairs mismatch'
                    with self.assertRaisesRegex(ValueError, '^' + expected + '$'):
                        m.validate_local_delta(a, bytes(buf))

    def test_posthash_clears_records(self):
        read = Path.read_bytes
        calls = 0
        def intercept(path):
            nonlocal calls
            data = read(path)
            if path == m.SOURCE:
                calls += 1
                if calls == 2:
                    return data + b'x'
            return data
        with patch.object(Path, 'read_bytes', intercept):
            result = m.run_split()
        self.assertEqual(result['error'], 'input changed during observation')
        self.assertEqual(result['modes'], {})
        self.assertFalse(result['passed'])

    def test_cli(self):
        for flags in ([], ['-O']):
            proc = subprocess.run([sys.executable, *flags, '-B', str(HERE / 'observe.py')], capture_output=True, text=True, timeout=180)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            r = json.loads(proc.stdout)
            self.assertFalse(r['passed'])
            for mode in ('c', 'cpp'):
                self.assertEqual(r['modes'][mode]['relocation_delta']['original_count'], 115)
                self.assertEqual(r['modes'][mode]['relocation_delta']['split_count'], 115)

if __name__ == '__main__':
    unittest.main()
