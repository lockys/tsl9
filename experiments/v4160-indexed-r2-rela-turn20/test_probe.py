import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import probe


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.row = {'name': 's', 'type': 'ADD_64', 'ntype': 16, 'paddr': 64}

    def test_schema_and_absent_addend(self):
        rows = probe.parse_output(json.dumps([self.row]))
        self.assertNotIn('addend', rows[0])
        self.assertNotIn('section', rows[0])

    def test_schema_rejected(self):
        for raw in ('{}', '[]', '[{"name":"s"}]', '[{"name":"s","name":"x"}]', 'not json'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                probe.parse_output(raw)
        bad = dict(self.row, ntype=True)
        with self.assertRaises(ValueError):
            probe.parse_output(json.dumps([bad]))

    def test_posthash_mismatch(self):
        data = b'original'
        with patch.object(probe, 'OBJECT_HASH', probe.digest(data)):
            probe.check_snapshots(data, data, data)
            for source, temporary in ((b'changed', data), (data, b'changed')):
                with self.assertRaises(ValueError):
                    probe.check_snapshots(data, source, temporary)

    def test_boundary_mutations_sticky_and_no_observations(self):
        original = b'o' * 22616
        tool = bytearray(128)
        tool[:2] = b'MZ'
        tool[60:64] = (64).to_bytes(4, 'little')
        tool[64:68] = b'PE\0\0'
        tool[68:70] = (0x8664).to_bytes(2, 'little')
        tool = bytes(tool)
        output = json.dumps([self.row]).encode()
        for stage in ('call', 'decode'):
            for victim in ('object', 'temporary object', 'r2'):
                with self.subTest(stage=stage, victim=victim), tempfile.TemporaryDirectory() as directory:
                    obj, r2 = Path(directory) / 'source', Path(directory) / 'r2'
                    obj.write_bytes(original)
                    r2.write_bytes(tool)
                    calls = []
                    temp = [None]
                    real_parse = probe.parse_output
                    real_check = probe.SnapshotGuard.check
                    restored = []

                    def mutate():
                        path = {'object': obj, 'temporary object': temp[0], 'r2': r2}[victim]
                        path.write_bytes(b'replaced')
                        return path

                    def call(argv, **kwargs):
                        calls.append(argv)
                        temp[0] = Path(argv[-1])
                        if stage == 'call':
                            mutate()
                        return type('Result', (), {'stdout': output})()

                    def decode(raw):
                        if stage == 'decode':
                            mutate()
                        return real_parse(raw)

                    def check(guard):
                        try:
                            return real_check(guard)
                        except ValueError:
                            path = {'object': obj, 'temporary object': temp[0], 'r2': r2}[victim]
                            path.write_bytes(tool if victim == 'r2' else original)
                            restored.append(True)
                            with self.assertRaisesRegex(ValueError, '^' + victim + ' snapshot mismatch$'):
                                real_check(guard)
                            raise

                    stdout, stderr = io.StringIO(), io.StringIO()
                    with patch.object(probe, 'OBJECT', obj), patch.object(probe, 'R2', r2), \
                         patch.object(probe, 'OBJECT_HASH', probe.digest(original)), \
                         patch.object(probe, 'R2_HASH', probe.digest(tool)), \
                         patch.object(probe.subprocess, 'run', side_effect=call), \
                         patch.object(probe, 'parse_output', side_effect=decode), \
                         patch.object(probe.SnapshotGuard, 'check', check), \
                         contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                        self.assertEqual(probe.main(), 1)
                    self.assertEqual(len(calls), 1)
                    self.assertTrue(restored)
                    self.assertEqual(stdout.getvalue(), '')
                    self.assertEqual(stderr.getvalue(), 'observation aborted: ' + victim + ' snapshot mismatch\n')

    def test_success_and_pre_second_call_mismatch(self):
        original = b'o' * 22616
        tool = bytearray(128)
        tool[:2] = b'MZ'
        tool[60:64] = (64).to_bytes(4, 'little')
        tool[64:68] = b'PE\0\0'
        tool[68:70] = (0x8664).to_bytes(2, 'little')
        tool = bytes(tool)
        for mutate in (False, True):
            with self.subTest(mutate=mutate), tempfile.TemporaryDirectory() as directory:
                obj, r2 = Path(directory) / 'source', Path(directory) / 'r2'
                obj.write_bytes(original)
                r2.write_bytes(tool)
                calls = []
                real_check = probe.SnapshotGuard.check
                checks = []

                def check(guard):
                    checks.append(1)
                    if mutate and len(checks) == 6:
                        r2.write_bytes(b'replaced')
                    return real_check(guard)

                def call(*args, **kwargs):
                    calls.append(1)
                    return type('Result', (), {'stdout': json.dumps([self.row]).encode()})()

                with patch.object(probe, 'OBJECT', obj), patch.object(probe, 'R2', r2), \
                     patch.object(probe, 'OBJECT_HASH', probe.digest(original)), \
                     patch.object(probe, 'R2_HASH', probe.digest(tool)), \
                     patch.object(probe.subprocess, 'run', side_effect=call), \
                     patch.object(probe.SnapshotGuard, 'check', check):
                    if mutate:
                        with self.assertRaisesRegex(ValueError, '^r2 snapshot mismatch$'):
                            probe.run()
                        self.assertEqual(len(calls), 1)
                    else:
                        result = probe.run()
                        self.assertEqual(len(calls), 2)
                        self.assertEqual(result['records'][0]['tool_ntype'], 16)
                        self.assertNotIn('raw_type_ntype', result['records'][0])

    def test_second_call_mutations_sticky_and_no_observations(self):
        original = b'o' * 22616
        tool = bytearray(128)
        tool[:2] = b'MZ'
        tool[60:64] = (64).to_bytes(4, 'little')
        tool[64:68] = b'PE\0\0'
        tool[68:70] = (0x8664).to_bytes(2, 'little')
        tool = bytes(tool)
        for victim in ('object', 'temporary object', 'r2'):
            with self.subTest(victim=victim), tempfile.TemporaryDirectory() as directory:
                obj, r2 = Path(directory) / 'source', Path(directory) / 'r2'
                obj.write_bytes(original)
                r2.write_bytes(tool)
                calls, restored = [], []
                real_check = probe.SnapshotGuard.check

                def call(argv, **kwargs):
                    calls.append(argv)
                    if argv[5] == 'iRj':
                        path = {'object': obj, 'temporary object': Path(argv[-1]), 'r2': r2}[victim]
                        path.write_bytes(b'replaced')
                    return type('Result', (), {'stdout': json.dumps([self.row]).encode()})()

                def check(guard):
                    try:
                        return real_check(guard)
                    except ValueError as exc:
                        self.assertEqual(str(exc), victim + ' snapshot mismatch')
                        path = {'object': obj, 'temporary object': guard.temp, 'r2': r2}[victim]
                        path.write_bytes(tool if victim == 'r2' else original)
                        restored.append(True)
                        with self.assertRaises(ValueError) as sticky:
                            real_check(guard)
                        self.assertEqual(str(sticky.exception), victim + ' snapshot mismatch')
                        raise

                stdout, stderr = io.StringIO(), io.StringIO()
                with patch.object(probe, 'OBJECT', obj), patch.object(probe, 'R2', r2), \
                     patch.object(probe, 'OBJECT_HASH', probe.digest(original)), \
                     patch.object(probe, 'R2_HASH', probe.digest(tool)), \
                     patch.object(probe.subprocess, 'run', side_effect=call), \
                     patch.object(probe.SnapshotGuard, 'check', check), \
                     contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    self.assertEqual(probe.main(), 1)
                self.assertEqual([argv[5] for argv in calls], ['irj', 'iRj'])
                self.assertEqual(restored, [True])
                self.assertEqual(stdout.getvalue(), '')
                self.assertEqual(stderr.getvalue(), 'observation aborted: ' + victim + ' snapshot mismatch\n')

    def test_tool_hash_and_arch_mismatch(self):
        data = bytearray(128)
        data[:2] = b'MZ'
        data[60:64] = (64).to_bytes(4, 'little')
        data[64:68] = b'PE\0\0'
        data[68:70] = (0x14c).to_bytes(2, 'little')
        with patch.object(probe, 'R2_HASH', probe.digest(data)), self.assertRaises(ValueError):
            probe.tool_check(data)
        with self.assertRaises(ValueError):
            probe.tool_check(b'wrong')


if __name__ == '__main__':
    unittest.main()
