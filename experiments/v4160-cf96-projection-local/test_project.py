import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import project


class ProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = project.bounded(project.BIN, 76800)
        cls.raw = project.bounded(project.EVIDENCE, 1024 * 1024)

    def test_projection_is_byte_only_and_contiguous(self):
        value = project.project(self.image, self.raw)
        self.assertEqual(len(value['rows']), 54)
        source = json.loads(self.raw)
        source_rows = next(f for f in source['selected_functions'] if f['name'] == project.NAME)['operations']
        for actual, original in zip(value['rows'], source_rows):
            self.assertEqual(set(actual), {'addr', 'size', 'bytes'})
            self.assertEqual(actual, {key: original[key] for key in ('addr', 'size', 'bytes')})
        data = b''.join(bytes.fromhex(row['bytes']) for row in value['rows'])
        self.assertEqual(len(data), 178)
        self.assertEqual(data, self.image[project.START-project.BASE:project.END-project.BASE])
        self.assertEqual(project.digest(data), project.WINDOW_SHA)
        self.assertEqual(project.project(self.image, self.raw), value)

    def test_cli_modes_and_invalid_arguments(self):
        script = str(project.ROOT / 'experiments/v4160-cf96-projection-local/project.py')
        outputs = []
        for optimization in ([], ['-O']):
            command = [sys.executable, *optimization, script]
            result = subprocess.run(command, capture_output=True, timeout=30, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stderr, b'')
            self.assertEqual(json.loads(result.stdout), project.project(self.image, self.raw))
            outputs.append(result.stdout)
            bad = subprocess.run(command + ['--invalid'], capture_output=True, timeout=30, check=False)
            self.assertEqual(bad.returncode, 1)
            self.assertEqual(bad.stdout, b'')
            self.assertEqual(bad.stderr.splitlines(), [b'usage: project.py'])
        self.assertEqual(outputs[0], outputs[1])

    def test_cli_missing_and_corrupt_inputs_fail_without_projection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / 'experiments' / 'local' / 'project.py'
            script.parent.mkdir(parents=True)
            script.write_bytes((Path(__file__).parent / 'project.py').read_bytes())
            image_path = root / project.BIN.relative_to(project.ROOT)
            evidence_path = root / project.EVIDENCE.relative_to(project.ROOT)
            image_path.parent.mkdir(parents=True)
            evidence_path.parent.mkdir(parents=True)
            image_path.write_bytes(self.image)
            cases = (('missing', None), ('corrupt', self.raw + b' '),
                     ('oversized', b'x' * (1024 * 1024 + 1)))
            for case, evidence in cases:
                if evidence is not None:
                    evidence_path.write_bytes(evidence)
                result = subprocess.run([sys.executable, script], capture_output=True,
                                        timeout=30, check=False)
                with self.subTest(case=case):
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, b'')
                    self.assertTrue(result.stderr)

    def test_repartitioned_evidence_is_not_decoded(self):
        doc = json.loads(self.raw)
        function = next(f for f in doc['selected_functions'] if f['name'] == project.NAME)
        rows = function['operations']
        self.assertEqual([r['size'] for r in rows[:4]], [2, 2, 2, 4])
        first, second, fourth = rows[0], rows[1], rows[3]
        merged = {'addr': first['addr'], 'size': 4, 'bytes': first['bytes'] + second['bytes']}
        split1 = {'addr': fourth['addr'], 'size': 2, 'bytes': fourth['bytes'][:4]}
        split2 = {'addr': fourth['addr'] + 2, 'size': 2, 'bytes': fourth['bytes'][4:]}
        function['operations'] = [merged, rows[2], split1, split2] + rows[4:]
        changed = json.dumps(doc).encode()
        with patch.object(project, 'EVIDENCE_SHA', hashlib.sha256(changed).hexdigest()):
            projected = project.project(self.image, changed)
        self.assertEqual(len(projected['rows']), 54)
        self.assertEqual(projected['rows'][0]['size'], 4)

    def test_pins_reject_changed_inputs(self):
        with self.assertRaisesRegex(ValueError, 'BIN identity'):
            project.project(self.image[:-1] + bytes([self.image[-1] ^ 1]), self.raw)
        with self.assertRaisesRegex(ValueError, 'evidence identity'):
            project.project(self.image, self.raw + b' ')

    def test_bounded_missing_and_size_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.bin'
            with self.assertRaises(FileNotFoundError):
                project.bounded(path, 4)
            path.write_bytes(b'1234')
            self.assertEqual(project.bounded(path, 4), b'1234')
            path.write_bytes(b'12345')
            with self.assertRaisesRegex(ValueError, 'input too large'):
                project.bounded(path, 4)

    def test_read_request_is_bounded(self):
        path = MagicMock()
        handle = path.open.return_value.__enter__.return_value
        handle.read.return_value = b'1234'
        self.assertEqual(project.bounded(path, 4), b'1234')
        path.open.assert_called_once_with('rb')
        handle.read.assert_called_once_with(5)

    def test_short_but_contiguous_repartition_rejected_at_end(self):
        doc = json.loads(self.raw)
        function = next(f for f in doc['selected_functions'] if f['name'] == project.NAME)
        rows = function['operations']
        self.assertEqual(rows[3]['size'], 4)
        rows[3]['size'] = 2
        pc = project.START
        for row in rows:
            row['addr'] = pc
            row['bytes'] = self.image[pc-project.BASE:pc-project.BASE+row['size']].hex()
            pc += row['size']
        self.assertEqual(pc, project.END - 2)
        raw = json.dumps(doc).encode()
        with patch.object(project, 'EVIDENCE_SHA', hashlib.sha256(raw).hexdigest()):
            with self.assertRaisesRegex(ValueError, 'boundary mismatch'):
                project.project(self.image, raw)

    def test_window_digest_is_enforced(self):
        with patch.object(project, 'WINDOW_SHA', '0' * 64):
            with self.assertRaisesRegex(ValueError, 'window identity mismatch'):
                project.project(self.image, self.raw)

    def test_re_pinned_mutations_are_rejected(self):
        kinds = ('row-byte', 'row-address', 'row-size', 'row-length', 'extra-row', 'missing-row',
                 'reorder', 'metadata', 'function-missing', 'function-duplicate', 'function-end')
        for kind in kinds:
            doc = json.loads(self.raw)
            function = next(f for f in doc['selected_functions'] if f['name'] == project.NAME)
            row = function['operations'][27]
            if kind == 'row-byte':
                b = bytearray.fromhex(row['bytes'])
                b[0] ^= 1
                row['bytes'] = b.hex()
            elif kind == 'row-address':
                row['addr'] += 2
            elif kind == 'row-size':
                row['size'] = 6
            elif kind == 'row-length':
                row['bytes'] = row['bytes'][:-2]
            elif kind == 'extra-row':
                function['operations'].append(dict(row))
            elif kind == 'missing-row':
                function['operations'].pop()
            elif kind == 'reorder':
                function['operations'][1], function['operations'][2] = function['operations'][2], function['operations'][1]
            elif kind == 'function-missing':
                function['name'] = 'different'
            elif kind == 'function-duplicate':
                doc['selected_functions'].append(function)
            elif kind == 'function-end':
                function['end'] += 2
            else:
                doc['nominal_image_base'] = 0
            raw = json.dumps(doc).encode()
            expected = ('row bytes mismatch' if kind == 'row-byte' else
                        'row structure mismatch' if kind in ('row-address', 'row-size', 'row-length', 'reorder') else
                        'row count mismatch' if kind in ('extra-row', 'missing-row') else
                        'metadata mismatch' if kind == 'metadata' else 'function mismatch')
            with self.subTest(kind=kind), patch.object(project, 'EVIDENCE_SHA', hashlib.sha256(raw).hexdigest()):
                with self.assertRaisesRegex(ValueError, expected):
                    project.project(self.image, raw)


if __name__ == '__main__':
    unittest.main()
