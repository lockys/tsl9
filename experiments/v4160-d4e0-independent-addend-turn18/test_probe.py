import importlib.util
import json
from pathlib import Path
import subprocess
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('probe', Path(__file__).with_name('probe.py'))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class ReceiptTests(unittest.TestCase):
    def test_snapshot_prehash_corruption_restored_before_exit(self):
        real_write = Path.write_bytes
        real_read = Path.read_bytes
        corrupted = {}
        observed = []

        def write(path, data):
            if path.name == 'original.c' and path.parent.name.startswith('d4e0 split '):
                corrupted[path] = data
                return real_write(path, data + b'corrupt')
            return real_write(path, data)

        def read(path):
            data = real_read(path)
            if path in corrupted:
                observed.append(data)
                real_write(path, corrupted.pop(path))
            return data

        with mock.patch.object(Path, 'write_bytes', write), mock.patch.object(Path, 'read_bytes', read):
            result = probe.run()
        self.assertEqual(len(observed), 1, 'source snapshot was not corrupted and read')
        self.assertTrue(observed[0].endswith(b'corrupt'))
        self.assertFalse(corrupted, 'source snapshot was not restored')
        self.assertFalse(result['passed'])
        self.assertFalse(result['local_checks_passed'])
        self.assertFalse(result['independent_local_passed'])
        self.assertEqual(result['posthash_status'], 'failed')
        self.assertEqual(result['posthash_reasons'], ['snapshot original prehash mismatch'])
        self.assertEqual(result['error'], 'posthash verification failed')
        self.assertEqual(result['modes'], {})
        self.assertEqual(result['inputs'], {})
        self.assertNotIn('snapshot_before', result)
        self.assertNotIn('snapshot_after', result)
        self.assertNotIn('rabin2_version', result)
        self.assertNotIn('rabin2_version_after', result)

    def test_later_tool_mutates_previous_control_then_restores(self):
        real_run = subprocess.run
        real_read = Path.read_bytes
        previous = None
        restore = {}

        def run(*args, **kwargs):
            nonlocal previous
            proc = real_run(*args, **kwargs)
            command = args[0]
            if command and str(command[-1]).endswith('c-original-unknown_type.o'):
                previous = Path(command[-1])
            elif command and str(command[-1]).endswith('c-split-unknown_type.o') and previous:
                original = real_read(previous)
                previous.write_bytes(original + b'changed')
                restore[previous] = original
            return proc

        def read(path):
            data = real_read(path)
            if path in restore:
                path.write_bytes(restore.pop(path))
            return data

        with mock.patch.object(probe.subprocess, 'run', side_effect=run), mock.patch.object(Path, 'read_bytes', read):
            result = probe.run()
        self.assertIsNotNone(previous, 'mutation controls were not reached')
        self.assertFalse(restore, 'the modified object was not checked and restored')
        self.assertEqual(result['error'], 'posthash verification failed')
        self.assertEqual(result['posthash_status'], 'failed')
        self.assertEqual(result['posthash_reasons'], ['mutation c original unknown_type posthash mismatch'])
        self.assertEqual(result['modes'], {})
        self.assertEqual(result['inputs'], {})
        self.assertNotIn('snapshot_before', result)
        self.assertNotIn('snapshot_after', result)

    def test_both_runs(self):
        root = Path(__file__).resolve().parent
        for filename in ('result.json', 'result-O.json'):
            d = json.loads((root / filename).read_text(encoding='utf-8'))
            self.assertFalse(d['passed'])
            self.assertFalse(d['independent_local_passed'])
            self.assertEqual(d['posthash_status'], 'passed')
            for mode in ('c', 'cpp'):
                for variant in ('original', 'split'):
                    r = d['modes'][mode]['rabin2'][variant]
                    self.assertEqual(r['relocations_Rj']['status'], 'addend_section_missing')
                    self.assertEqual(r['alternate_A_Rj']['status'], 'addend_section_missing')
                    self.assertGreater(sum(len(s['records']) for s in r['raw_r2']), 0)
                    for s in r['raw_r2']:
                        self.assertEqual(s['raw_hex'], ''.join(x['hex'] for x in s['records']))
                        for x in s['records']:
                            self.assertEqual(bytes(json.loads(x['r2_stdout'])).hex(), x['hex'])
                    controls = r['mutation_controls']
                    self.assertEqual(controls['unknown_type']['parser']['type'], 255)
                    self.assertEqual(controls['mutated_addend']['parser']['addend'], -1234567)
                    self.assertTrue(controls['malformed_elf']['parser'].startswith('rejected:'))
                    for c in controls.values():
                        self.assertEqual(c['object_sha256_before'], c['object_sha256_after'])
                        self.assertEqual(bytes(json.loads(c['r2_stdout'])).hex(), c['bytes_hex'])


if __name__ == '__main__':
    unittest.main()
