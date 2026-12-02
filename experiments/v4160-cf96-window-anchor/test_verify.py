import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('cf96_anchor', Path(__file__).with_name('verify.py'))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class TestAnchor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = v.bounded(v.BIN, 76800)
        cls.raw = v.bounded(v.EVIDENCE, 1024 * 1024)

    def test_reference(self):
        self.assertEqual(v.verify(self.image, self.raw), (54, 178))

    def test_image_rejected(self):
        bad = bytearray(self.image)
        bad[v.START - v.BASE] ^= 1
        with self.assertRaisesRegex(ValueError, 'BIN identity'):
            v.verify(bytes(bad), self.raw)
        with self.assertRaisesRegex(ValueError, 'BIN identity'):
            v.verify(self.image[:-1], self.raw)

    def test_evidence_rejected(self):
        with self.assertRaisesRegex(ValueError, 'evidence identity'):
            v.verify(self.image, self.raw + b' ')

    def test_window_guard_independently(self):
        import hashlib
        bad = bytearray(self.image)
        bad[v.START - v.BASE] ^= 1
        image = bytes(bad)
        with patch.object(v, 'BIN_SHA', hashlib.sha256(image).hexdigest()):
            with self.assertRaisesRegex(ValueError, 'window mismatch'):
                v.verify(image, self.raw)

    def test_selected_row_mutations(self):
        # Replace the pin only for each synthetic evidence document; the production
        # pin is never changed. The mutation must reach the structural checks.
        for index, key, value, error in [(0, 'addr', v.START + 2, 'noncontiguous'),
                                          (0, 'bytes', '0000', 'row bytes mismatch'),
                                          (27, 'bytes', None, 'row bytes mismatch'),
                                          (53, 'bytes', None, 'row bytes mismatch'),
                                          (0, 'size', 4, 'noncontiguous'),
                                          (53, 'size', 4, 'noncontiguous')]:
            doc = json.loads(self.raw)
            function = next(f for f in doc['selected_functions'] if f['name'] == 'tsl9_feature_external_cf96')
            rows = [r for r in function['operations'] if v.START <= r['addr'] < v.END]
            if value is None:
                encoded = bytearray.fromhex(rows[index]['bytes'])
                encoded[0] ^= 1
                value = encoded.hex()
            rows[index][key] = value
            raw = json.dumps(doc).encode()
            import hashlib
            with self.subTest(index=index, key=key), patch.object(v, 'EVIDENCE_SHA', hashlib.sha256(raw).hexdigest()):
                with self.assertRaisesRegex(ValueError, error):
                    v.verify(self.image, raw)

    def test_evidence_structure_mutations(self):
        import hashlib
        for mutation, error in [('metadata', 'metadata mismatch'), ('duplicate', 'function mismatch'),
                                ('missing', 'function mismatch'), ('count', 'row count mismatch'),
                                ('start', 'function boundaries mismatch'), ('end', 'function boundaries mismatch')]:
            doc = json.loads(self.raw)
            functions = doc['selected_functions']
            function = next(f for f in functions if f['name'] == 'tsl9_feature_external_cf96')
            if mutation == 'metadata':
                doc['nominal_image_base'] += 1
            elif mutation == 'duplicate':
                functions.append(function)
            elif mutation == 'missing':
                functions.remove(function)
            elif mutation in ('start', 'end'):
                function[mutation] += 2
            else:
                function['operations'] = [r for r in function['operations'] if r['addr'] != v.START]
            raw = json.dumps(doc).encode()
            with self.subTest(mutation=mutation), patch.object(v, 'EVIDENCE_SHA', hashlib.sha256(raw).hexdigest()):
                with self.assertRaisesRegex(ValueError, error):
                    v.verify(self.image, raw)

    def test_outside_rows_are_rejected_even_when_crossing_start(self):
        import hashlib
        for address, size in ((v.START - 2, 4), (v.START - 4, 2), (v.END, 2)):
            doc = json.loads(self.raw)
            function = next(f for f in doc['selected_functions'] if f['name'] == 'tsl9_feature_external_cf96')
            function['operations'].insert(0, {'addr': address, 'size': size, 'bytes': '00' * size})
            raw = json.dumps(doc).encode()
            with self.subTest(address=address, size=size), patch.object(v, 'EVIDENCE_SHA', hashlib.sha256(raw).hexdigest()):
                with self.assertRaisesRegex(ValueError, '^row starts outside window$'):
                    v.verify(self.image, raw)

    def test_disassembly_annotations_are_not_verified(self):
        # The pin replacement models a different input document. It deliberately
        # demonstrates that byte consistency is not a disassembly validator.
        import hashlib
        doc = json.loads(self.raw)
        function = next(f for f in doc['selected_functions'] if f['name'] == 'tsl9_feature_external_cf96')
        row = next(r for r in function['operations'] if r['addr'] == v.START)
        row['disasm'] = 'deliberately incorrect instruction'
        row['opcode'] = 'deliberately incorrect instruction'
        row['esil'] = 'deliberately incorrect semantics'
        raw = json.dumps(doc).encode()
        with patch.object(v, 'EVIDENCE_SHA', hashlib.sha256(raw).hexdigest()):
            self.assertEqual(v.verify(self.image, raw), (54, 178))

    def test_last_row_crosses_window_boundary(self):
        import hashlib
        doc = json.loads(self.raw)
        function = next(f for f in doc['selected_functions'] if f['name'] == 'tsl9_feature_external_cf96')
        row = next(r for r in function['operations'] if r['addr'] == v.END - 2)
        row['size'] = 4
        row['bytes'] = self.image[v.END - 2 - v.BASE:v.END + 2 - v.BASE].hex()
        raw = json.dumps(doc).encode()
        with patch.object(v, 'EVIDENCE_SHA', hashlib.sha256(raw).hexdigest()):
            with self.assertRaisesRegex(ValueError, '^boundary mismatch$'):
                v.verify(self.image, raw)

    def test_cli_is_incomplete(self):
        import subprocess
        import sys
        for optimized in (False, True):
            command = [sys.executable] + (['-O'] if optimized else []) + [str(Path(v.__file__))]
            result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=30)
            with self.subTest(optimized=optimized):
                self.assertEqual(result.returncode, 2)
                self.assertIn('INCOMPLETE:', result.stdout)
                self.assertIn('54 recorded rows, 178 bytes', result.stdout)

    def test_cli_rejects_invalid_inputs(self):
        import shutil
        import subprocess
        import sys
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            script = root / 'experiments/v4160-cf96-window-anchor/verify.py'
            script.parent.mkdir(parents=True)
            shutil.copyfile(v.__file__, script)
            image = root / v.BIN.relative_to(v.ROOT)
            evidence = root / v.EVIDENCE.relative_to(v.ROOT)
            image.parent.mkdir(parents=True)
            evidence.parent.mkdir(parents=True)
            for target in ('image', 'evidence'):
                for case in ('missing', 'oversized', 'corrupt'):
                    image.write_bytes(self.image)
                    evidence.write_bytes(self.raw)
                    path = image if target == 'image' else evidence
                    data = self.image if target == 'image' else self.raw
                    if case == 'missing':
                        path.unlink()
                        diagnostic = 'FileNotFoundError'
                    elif case == 'oversized':
                        limit = 76800 if target == 'image' else 1024 * 1024
                        path.write_bytes(data + b'x' * (limit + 1 - len(data)))
                        diagnostic = 'input too large'
                    else:
                        path.write_bytes(bytes([data[0] ^ 1]) + data[1:])
                        diagnostic = 'BIN identity mismatch' if target == 'image' else 'evidence identity mismatch'
                    for optimized in (False, True):
                        command = [sys.executable] + (['-O'] if optimized else []) + [str(script)]
                        result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=30)
                        with self.subTest(target=target, case=case, optimized=optimized):
                            self.assertNotEqual(result.returncode, 0)
                            self.assertNotEqual(result.returncode, 2)
                            self.assertNotIn('INCOMPLETE:', result.stdout)
                            self.assertIn(diagnostic, result.stderr)

    def test_bounded(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'input'
            path.write_bytes(b'abc')
            self.assertEqual(v.bounded(path, 3), b'abc')
            with self.assertRaisesRegex(ValueError, 'too large'):
                v.bounded(path, 2)


if __name__ == '__main__':
    unittest.main()
