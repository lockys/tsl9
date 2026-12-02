import json
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path
import observe


class SectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (observe.ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/c/unit.o').read_bytes()
        cls.name = '.text.tsl9_feature_state_records_provider_105c4'
        cls.off = struct.unpack_from('<I', cls.data, 32)[0]
        count = struct.unpack_from('<H', cls.data, 48)[0]
        names_index = struct.unpack_from('<H', cls.data, 50)[0]
        names_pos = struct.unpack_from('<I', cls.data, cls.off + names_index * 40 + 16)[0]
        for i in range(count):
            h = cls.off + i * 40
            n = struct.unpack_from('<I', cls.data, h)[0] + names_pos
            end = cls.data.index(b'\0', n)
            if cls.data[n:end].decode('ascii') == cls.name:
                cls.h = h
                break
        else:
            raise ValueError('target missing')

    def test_data_and_flags(self):
        self.assertTrue(observe.compare_objects(self.data, self.data)['equal'])
        changed = bytearray(self.data)
        pos = struct.unpack_from('<I', changed, self.h + 16)[0]
        changed[pos] ^= 1
        self.assertEqual(observe.compare_objects(self.data, changed)['difference_names'], [self.name])
        changed = bytearray(self.data)
        changed[self.h + 8] ^= 1
        self.assertEqual(observe.compare_objects(self.data, changed)['difference_names'], [self.name])

    def test_address_and_digest_collision(self):
        changed = bytearray(self.data)
        struct.pack_into('<I', changed, self.h + 12, 0x1000)
        comparison = observe.compare_objects(self.data, changed)
        self.assertEqual(comparison['difference_names'], [self.name])
        self.assertEqual(next(x for x in comparison['fresh'] if x['name'] == self.name)['addr'], 0x1000)
        changed = bytearray(self.data)
        pos = struct.unpack_from('<I', changed, self.h + 16)[0]
        changed[pos] ^= 1
        with mock.patch.object(observe, 'digest', return_value='same'):
            self.assertEqual(observe.compare_objects(self.data, changed)['difference_names'], [self.name])

    def test_reject_unknown_and_duplicate(self):
        changed = bytearray(self.data)
        struct.pack_into('<I', changed, self.h + 4, 0xdead)
        with self.assertRaisesRegex(ValueError, '^unknown allocated section type: ' + self.name.replace('.', r'\.') + '$'):
            observe.compare_objects(self.data, changed)
        changed = bytearray(self.data)
        # Rename another allocated section to the target's existing name.
        for h in range(self.off + 40, len(changed), 40):
            if h != self.h and struct.unpack_from('<I', changed, h + 8)[0] & 2:
                struct.pack_into('<I', changed, h, struct.unpack_from('<I', changed, self.h)[0])
                break
        with self.assertRaisesRegex(ValueError, '^duplicate or empty allocated section name: ' + self.name.replace('.', r'\.') + '$'):
            observe.compare_objects(self.data, changed)

    def test_bounds_and_nobits(self):
        with self.assertRaisesRegex(ValueError, 'section table out of bounds'):
            observe.alloc_sections(self.data[:-1])
        changed = bytearray(self.data)
        struct.pack_into('<I', changed, self.h + 4, 8)
        entry = next(x for x in observe.alloc_sections(changed) if x['name'] == self.name)
        self.assertIsNone(entry['raw_sha256'])
        self.assertEqual(observe.compare_objects(self.data, changed)['difference_names'], [self.name])
        other = bytearray(changed)
        struct.pack_into('<I', other, self.h + 16, 0xffffffff)
        self.assertTrue(observe.compare_objects(changed, other)['equal'])
        struct.pack_into('<I', other, self.h + 20, entry['size'] + 1)
        self.assertEqual(observe.compare_objects(changed, other)['difference_names'], [self.name])


class PosthashTests(unittest.TestCase):
    def test_posthash_after_compile_fails_closed(self):
        original = observe.subprocess.run
        for fail_at in (1, 2):
            with self.subTest(compile_number=fail_at):
                count = [0]
                def run_and_mutate(*args, **kwargs):
                    proc = original(*args, **kwargs)
                    cmd = args[0]
                    if '-c' in cmd:
                        count[0] += 1
                        if count[0] == fail_at:
                            Path(cmd[cmd.index('-c') + 1]).write_bytes(b'changed')
                    return proc
                with mock.patch.object(observe.subprocess, 'run', side_effect=run_and_mutate):
                    record = observe.run()
                self.assertEqual(count[0], fail_at, record.get('error'))
                self.assertEqual(record['error'], 'snapshot changed')
                self.assertFalse(record['source_preprocess_checks_passed'])
                self.assertFalse(record['fresh_objects_built'])
                self.assertFalse(record['allocated_sections_match'])
                self.assertFalse(record['passed'])
                for mode in ('c', 'cpp'):
                    details = record['modes'].get(mode, {})
                    self.assertFalse(details.get('preprocess_passed', False))
                    self.assertFalse(details.get('compile', {}).get('object_captured', False))


class CliTests(unittest.TestCase):
    def test_late_input_posthash_failure(self):
        harness = '''\
import runpy
import sys
from pathlib import Path
from unittest import mock

script = Path(sys.argv[1])
source = Path(sys.argv[2])
original = Path.read_bytes
count = 0

def read_bytes(path):
    global count
    data = original(path)
    if path == source:
        count += 1
        if count == 2:
            return data + b"changed"
    return data

sys.argv = [str(script)]
with mock.patch.object(Path, "read_bytes", read_bytes):
    runpy.run_path(str(script), run_name="__main__")
'''
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'harness.py'
            path.write_text(harness, encoding='utf-8')
            for optimized in (False, True):
                with self.subTest(optimized=optimized):
                    cmd = [sys.executable, '-B']
                    if optimized:
                        cmd.append('-O')
                    cmd.extend([str(path), str(Path(observe.__file__).resolve()), str(observe.SOURCE)])
                    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
                    record = json.loads(proc.stdout)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    self.assertEqual(record['error'], 'input changed during observation')
                    for key in ('passed', 'allocated_sections_match', 'source_preprocess_checks_passed', 'fresh_objects_built'):
                        self.assertIs(record[key], False)
                    self.assertEqual(set(record['modes']), {'c', 'cpp'})
                    for details in record['modes'].values():
                        self.assertEqual(details['compile']['exit'], 0)
                        self.assertIs(details['preprocess_passed'], False)
                        self.assertIs(details['compile']['object_captured'], False)
                        self.assertNotIn('alloc_sections', details)

    def test_actual_build_and_failure(self):
        for optimized in (False, True):
            for negative in (False, True):
                with self.subTest(optimized=optimized, negative=negative):
                    cmd = [sys.executable, '-B']
                    if optimized:
                        cmd.append('-O')
                    cmd.append(str(Path(observe.__file__).resolve()))
                    if negative:
                        cmd.extend(['--negative', 'missing-header'])
                    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
                    record = json.loads(proc.stdout)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    self.assertIs(record['passed'], False)
                    if negative:
                        self.assertIs(record['allocated_sections_match'], False)
                    else:
                        self.assertTrue(record['source_preprocess_checks_passed'], record.get('error'))
                        self.assertTrue(record['fresh_objects_built'], record.get('error'))
                        self.assertEqual(record['pre'], record['post'])
                        self.assertEqual(record['allocated_sections_match'],
                                         all(record['modes'][mode]['alloc_sections']['equal'] for mode in ('c', 'cpp')))


if __name__ == '__main__':
    unittest.main()
