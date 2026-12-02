import json
import struct
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock
import observe


def elf(with_target=True):
    names = b'\0.shstrtab\0.text.other\0' + observe.TARGET.encode() + b'\0'
    data = bytearray(52)
    names_off = len(data)
    data.extend(names)
    other_off = len(data)
    data.extend(b'ABCD')
    target_off = len(data)
    data.extend(b'EFGH')
    while len(data) % 4:
        data.append(0)
    shoff = len(data)
    headers = [(0,)*10, (1, 3, 0, 0, names_off, len(names), 0, 0, 1, 0),
               (11, 1, 6, 0, other_off, 4, 0, 0, 4, 0)]
    if with_target:
        headers.append((23, 1, 6, 0, target_off, 4, 0, 0, 4, 0))
    for h in headers:
        data.extend(struct.pack('<10I', *h))
    struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, b'\x7fELF\x01\x01\x01', 1, 243, 1, 0, 0, shoff, 0, 52, 0, 0, 40, len(headers), 1)
    return data, other_off, shoff + 2 * 40


class TestParser(unittest.TestCase):
    def test_actual_parser_and_byte_and_flags_mutations(self):
        original, _, _ = elf()
        split, offset, header = elf(False)
        self.assertEqual(observe.alloc_sections(original)[1]['name'], observe.TARGET)
        self.assertTrue(observe.split_compare(original, split)['equal'])
        mutated = bytearray(split)
        mutated[offset] ^= 1
        result = observe.split_compare(original, mutated)
        self.assertEqual(result['changed'], {'.text.other': ['raw_bytes']})
        mutated = bytearray(split)
        struct.pack_into('<I', mutated, header + 8, 3)
        result = observe.split_compare(original, mutated)
        self.assertEqual(result['changed'], {'.text.other': ['flags']})
        self.assertFalse(result['equal'])


class TestPublication(unittest.TestCase):
    def test_fresh_real_elf_section_presence(self):
        captured = []
        compare = observe.split_compare

        def capture(original, split):
            # Capture only the unmodified baseline pair, not run_split's mutations.
            if len(captured) < 2 and observe.TARGET not in {
                section['name'] for section in observe.alloc_sections(split)
            }:
                result = compare(original, split)
                if result['equal']:
                    captured.append((bytes(original), bytes(split)))
                return result
            return compare(original, split)

        with mock.patch.object(observe, 'split_compare', side_effect=capture):
            record = observe.run_split()
        self.assertTrue(record['split_compile_succeeded'], record.get('error'))
        self.assertTrue(record['non_target_alloc_match'], record.get('error'))
        self.assertEqual(len(captured), 2)

        for original, split in captured:
            baseline = compare(original, split)
            self.assertTrue(baseline['equal'])
            self.assertEqual((baseline['missing'], baseline['added'], baseline['changed']),
                             ([observe.TARGET], [], {}))
            present = compare(original, original)
            self.assertFalse(present['equal'])
            self.assertEqual((present['missing'], present['added'], present['changed']), ([], [], {}))

            fields = struct.unpack_from('<16sHHIIIIIHHHHHH', split)
            off, count, names_index = fields[6], fields[12], fields[13]
            headers = [struct.unpack_from('<10I', split, off + i * 40) for i in range(count)]
            names = headers[names_index]
            table = split[names[4]:names[4] + names[5]]
            def name(h):
                return table[h[0]:].split(b'\0', 1)[0].decode('ascii')

            removed_index = next(i for i, h in enumerate(headers)
                                 if h[2] & 2 and name(h) != observe.TARGET)
            removed_name = name(headers[removed_index])
            removed = bytearray(split)
            struct.pack_into('<I', removed, off + removed_index * 40 + 8,
                             headers[removed_index][2] & ~2)
            observe.alloc_sections(removed)
            result = compare(original, removed)
            self.assertFalse(result['equal'])
            self.assertEqual(result['missing'], sorted([observe.TARGET, removed_name]))
            self.assertEqual((result['added'], result['changed']), ([], {}))

            allocated_names = {section['name'] for section in observe.alloc_sections(split)}
            extra_index = next(i for i, h in enumerate(headers)
                               if h[1] == 1 and not h[2] & 2 and len(name(h)) > 1
                               and name(h)[1:] not in allocated_names
                               and h[4] + h[5] <= len(split)
                               and (h[8] == 0 or h[8] & (h[8] - 1) == 0))
            extra_name = name(headers[extra_index])[1:]
            extra = bytearray(split)
            struct.pack_into('<I', extra, off + extra_index * 40,
                             headers[extra_index][0] + 1)
            struct.pack_into('<I', extra, off + extra_index * 40 + 8,
                             headers[extra_index][2] | 2)
            observe.alloc_sections(extra)
            result = compare(original, extra)
            self.assertFalse(result['equal'])
            self.assertEqual((result['missing'], result['added'], result['changed']),
                             ([observe.TARGET], [extra_name], {}))

    def test_cli_real_compilation_normal_and_optimized(self):
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                proc = subprocess.run([sys.executable, *flags, observe.__file__], capture_output=True, text=True, timeout=180)
                record = json.loads(proc.stdout)
                self.assertEqual(proc.returncode, 1, record.get('error'))
                self.assertFalse(record['passed'])
                self.assertTrue(record['split_compile_succeeded'], record.get('error'))
                self.assertTrue(record['non_target_alloc_match'])

    def test_observed_difference(self):
        original_compare = observe.split_compare
        calls = 0
        def compare(original, split):
            nonlocal calls
            calls += 1
            if calls == 1:
                _, split = observe.mutate_non_target(split)
            return original_compare(original, split)
        with mock.patch.object(observe, 'split_compare', side_effect=compare):
            record = observe.run_split()
        self.assertFalse(record['passed'])
        self.assertTrue(record['split_compile_succeeded'], record.get('error'))
        self.assertFalse(record['non_target_alloc_match'])
        self.assertTrue(record['modes']['c']['comparison']['changed'])

    def test_late_posthash_failure_discards_nested_data(self):
        read_bytes = Path.read_bytes
        reads = 0
        def read(path):
            nonlocal reads
            data = read_bytes(path)
            if path == observe.SOURCE:
                reads += 1
                if reads == 2:
                    return data + b'changed'
            return data
        with mock.patch.object(Path, 'read_bytes', read):
            record = observe.run_split()
        self.assertEqual(record['error'], 'input changed during observation')
        self.assertFalse(record['passed'])
        self.assertFalse(record['split_compile_succeeded'])
        self.assertFalse(record['non_target_alloc_match'])
        self.assertEqual(record['modes'], {})

    def test_mutated_invalid_elf_reason(self):
        with mock.patch.object(observe, 'mutate_non_target', return_value=('x', b'invalid')):
            record = observe.run_split()
        self.assertEqual(record['error'], 'invalid ELF identification')
        self.assertEqual(record['modes'], {})
        self.assertFalse(record['split_compile_succeeded'])


if __name__ == '__main__':
    unittest.main()
