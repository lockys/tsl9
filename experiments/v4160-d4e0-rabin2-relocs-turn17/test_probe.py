import importlib.util
import json
from pathlib import Path
import struct
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('probe17', Path(__file__).with_name('probe.py'))
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class Tests(unittest.TestCase):
    def test_fresh_and_mutations(self):
        real = p.rabin_snapshot
        seen = []
        def inspect(obj, data, env, cwd, option='-Rj', execute=None):
            snap = real(obj, data, env, cwd, option, execute=execute)
            if option == '-Rj':
                rows = json.loads(snap['stdout'])['relocs']
                self.assertTrue(rows)
                altered = [dict(x) for x in rows]
                altered[0]['ntype'] ^= 1
                self.assertFalse(p.assess_relocations(data, altered)['partial_match'])
                self.assertFalse(p.assess_relocations(data, rows + [rows[0]])['partial_match'])
                inv = p.relocation_inventory(data)
                section = next(x for x in inv if x['entries'])
                modified = bytearray(data)
                pos = section['entries'][0]['file_offset']
                info = struct.unpack_from('<I', modified, pos + 4)[0]
                struct.pack_into('<I', modified, pos + 4, (info & ~255) | 255)
                self.assertFalse(p.assess_relocations(bytes(modified), rows)['partial_match'])
                seen.append(1)
            return snap
        with mock.patch.object(p, 'rabin_snapshot', side_effect=inspect):
            result = p.run()
        self.assertEqual(len(seen), 4)
        self.assertFalse(result['passed'])
        self.assertFalse(result['local_checks_passed'])
        self.assertFalse(result['independent_local_passed'])
        self.assertIn('omits raw addends', result['error'])

    def test_relocation_failures_and_receipts(self):
        real_run = p.subprocess.run
        for case, expected in [('exit', 'tool_exit_nonzero'), ('json', 'invalid_relocation_json'), ('items', 'partial_multiset_mismatch'), ('changed', 'tool_exit_nonzero')]:
            with self.subTest(case=case):
                def invoke(args, **kwargs):
                    proc = real_run(args, **kwargs)
                    if '-Rj' in args:
                        if case in ('exit', 'changed'):
                            proc.returncode = 7
                            proc.stderr = (str(kwargs['cwd']) + '/failure').encode()
                        elif case == 'json':
                            proc.stdout = b'{invalid'
                        else:
                            payload = json.loads(proc.stdout)
                            payload['relocs'][0]['ntype'] ^= 1
                            proc.stdout = json.dumps(payload).encode()
                        if case == 'changed':
                            (Path(kwargs['cwd']) / 'original.c').write_bytes(b'changed')
                    return proc
                with mock.patch.object(p.subprocess, 'run', side_effect=invoke):
                    result = p.run()
                if case == 'changed':
                    self.assertEqual(result['posthash_status'], 'failed')
                    self.assertEqual(result['modes'], {})
                    self.assertEqual(result['inputs'], {})
                    self.assertEqual(result['error'], 'posthash verification failed')
                    self.assertIn('snapshot original posthash mismatch', result['posthash_reasons'])
                    continue
                receipt = result['modes']['c']['rabin2']['original']['relocations_Rj']
                self.assertEqual(receipt['status'], expected)
                self.assertEqual(result['error'], expected)
                self.assertIn('stdout', receipt)
                self.assertIn('stderr', receipt)
                self.assertNotIn(str(Path(p.__file__).parent), receipt['stderr'])
                self.assertFalse(result['local_checks_passed'])
                self.assertEqual(result['posthash_status'], 'passed')

    def test_missing_required_fields(self):
        real_run = p.subprocess.run
        for field in ('paddr', 'ntype', 'name'):
            with self.subTest(field=field):
                def invoke(args, **kwargs):
                    proc = real_run(args, **kwargs)
                    if '-Rj' in args:
                        payload = json.loads(proc.stdout)
                        del payload['relocs'][0][field]
                        proc.stdout = json.dumps(payload).encode()
                    return proc
                with mock.patch.object(p.subprocess, 'run', side_effect=invoke):
                    result = p.run()
                self.assertEqual(result['error'], 'missing_required_fields')
                self.assertEqual(result['modes']['c']['rabin2']['original']['relocations_Rj']['status'], 'missing_required_fields')
                self.assertEqual(result['posthash_status'], 'passed')
                self.assertFalse(result['passed'])

    def test_transient_posthash_is_sticky(self):
        real_run = p.subprocess.run
        real_sha = p.sha
        for target in ('snapshot', 'object', 'tool'):
            with self.subTest(target=target):
                changed = []
                def invoke(args, **kwargs):
                    proc = real_run(args, **kwargs)
                    if '-rj' in args and not changed:
                        if target == 'tool':
                            changed.append(('tool', None))
                        else:
                            path = Path(kwargs['cwd']) / ('original.c' if target == 'snapshot' else 'coriginal.o')
                            original = path.read_bytes()
                            path.write_bytes(b'changed')
                            changed.append((path, original))
                    return proc
                def hashing(data):
                    if changed and changed[0][0] == 'tool' and real_sha(data) == p.RABIN_PIN:
                        changed.clear()
                        return '0' * 64
                    if changed and changed[0][0] != 'tool' and data == b'changed':
                        path, original = changed.pop()
                        path.write_bytes(original)
                    return real_sha(data)
                with mock.patch.object(p.subprocess, 'run', side_effect=invoke), mock.patch.object(p, 'sha', side_effect=hashing):
                    result = p.run()
                self.assertEqual(result['posthash_status'], 'failed')
                self.assertEqual(result['modes'], {})
                self.assertEqual(result['inputs'], {})
                self.assertNotIn('snapshot_after', result)
                self.assertNotIn('rabin2_version', result)
                self.assertTrue(any(('rabin2' if target == 'tool' else 'original' if target == 'snapshot' else 'object') in x for x in result['posthash_reasons']))
                self.assertFalse(result['passed'])
                self.assertFalse(result['local_checks_passed'])
                self.assertFalse(result['independent_local_passed'])

    def test_later_tool_mutates_prior_object_and_hides_failure(self):
        real_run = p.subprocess.run
        real_sha = p.sha
        for stage in ('preprocess', 'compile', 'rabin'):
            with self.subTest(stage=stage):
                changed = []
                def invoke(args, **kwargs):
                    proc = real_run(args, **kwargs)
                    cwd = kwargs.get('cwd')
                    if cwd and not changed and (Path(cwd) / 'coriginal.o').exists():
                        split = any('split.c' in str(x) or 'csplit.o' in str(x) for x in args)
                        matches = (stage == 'preprocess' and '-E' in args or
                                   stage == 'compile' and '-c' in args or
                                   stage == 'rabin' and '-rj' in args)
                        if split and matches:
                            path = Path(cwd) / 'coriginal.o'
                            original = path.read_bytes()
                            path.write_bytes(b'changed prior object')
                            source = Path(cwd) / 'original.c'
                            source.write_bytes(b'changed source')
                            changed.append((path, original))
                            proc.returncode = 73
                            proc.stderr = b'SECRET_TOOL_STATUS'
                    return proc
                def hashing(data):
                    if data == b'changed prior object':
                        path, original = changed[0]
                        path.write_bytes(original)
                    return real_sha(data)
                with mock.patch.object(p.subprocess, 'run', side_effect=invoke), mock.patch.object(p, 'sha', side_effect=hashing):
                    result = p.run()
                self.assertTrue(changed)
                self.assertEqual(result['error'], 'posthash verification failed')
                self.assertEqual(result['posthash_status'], 'failed')
                self.assertEqual(result['modes'], {})
                self.assertTrue(any('object c original posthash mismatch' in reason for reason in result['posthash_reasons']))
                self.assertIn('snapshot original posthash mismatch', result['posthash_reasons'])
                self.assertNotIn('SECRET_TOOL_STATUS', json.dumps(result))
                self.assertNotIn('tool_exit_nonzero', json.dumps(result))

    def test_hash_guard(self):
        with mock.patch.object(p, 'RABIN_PIN', '0' * 64):
            result = p.run()
        self.assertEqual(result['error'], 'posthash verification failed')
        self.assertFalse(result['passed'])


if __name__ == '__main__':
    unittest.main()
