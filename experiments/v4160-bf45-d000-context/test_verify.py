import hashlib
import json
import unittest
from unittest.mock import patch

import verify as v


class VerificationTests(unittest.TestCase):
    def test_real_inputs(self):
        self.assertEqual(v.verify(), 17)
        self.assertEqual(v.ROWS[-1][0] + len(bytes.fromhex(v.ROWS[-1][1])), 0xd030)

    def test_missing_inputs(self):
        for missing in (v.EVIDENCE, v.BIN):
            with self.subTest(missing=missing), patch.object(v, 'read_bounded') as read:
                def load(path, limit):
                    if path == missing:
                        raise FileNotFoundError(str(path))
                    return b'other'
                read.side_effect = load
                with self.assertRaises(FileNotFoundError):
                    v.verify()

    def test_changed_inputs(self):
        evidence, image = v.read_bounded(v.EVIDENCE, 1024 * 1024), v.read_bounded(v.BIN, 76800)
        for e, b, message in ((evidence + b' ', image, 'evidence pin mismatch'),
                              (evidence, image[:-1], 'BIN pin mismatch'),
                              (evidence, bytes([image[0] ^ 1]) + image[1:], 'BIN pin mismatch')):
            with self.subTest(message=message, length=len(b)), patch.object(v, 'read_bounded') as read:
                read.side_effect = lambda path, limit: e if path == v.EVIDENCE else b
                with self.assertRaisesRegex(ValueError, message):
                    v.verify()

    def test_bounded_reads(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input'
            path.write_bytes(b'1234')
            self.assertEqual(v.read_bounded(path, 4), b'1234')
            with self.assertRaisesRegex(ValueError, 'input exceeds size limit'):
                v.read_bounded(path, 3)
            with self.assertRaises(FileNotFoundError):
                v.read_bounded(path.with_name('missing'), 4)
            for limit in (1024 * 1024, 76800):
                path.write_bytes(b'x' * limit)
                self.assertEqual(len(v.read_bounded(path, limit)), limit)
            path.write_bytes(b'x' * (1024 * 1024 + 1))
            with self.assertRaisesRegex(ValueError, 'input exceeds size limit'):
                v.verify(evidence_path=path)
            path.write_bytes(b'x' * 76801)
            with self.assertRaisesRegex(ValueError, 'input exceeds size limit'):
                v.verify(bin_path=path)

    def test_reader_requests_bounded_amount(self):
        from unittest.mock import MagicMock
        path = MagicMock()
        stream = path.open.return_value.__enter__.return_value
        stream.read.return_value = b'abc'
        self.assertEqual(v.read_bounded(path, 3), b'abc')
        path.open.assert_called_once_with('rb')
        stream.read.assert_called_once_with(4)

    def test_structural_rejections_with_recomputed_pins(self):
        import copy
        evidence = json.loads(v.read_bounded(v.EVIDENCE, 1024 * 1024))
        image = v.read_bounded(v.BIN, 76800)
        def function(data):
            return next(f for f in data['selected_functions'] if f['name'] == 'tsl9_feature_external_cf96')
        cases = []
        data = copy.deepcopy(evidence)
        data['nominal_image_base'] ^= 1
        cases.append((data, 'evidence metadata mismatch'))
        for field in ('firmware', 'firmware_sha256'):
            data = copy.deepcopy(evidence)
            data[field] += 'x'
            cases.append((data, 'evidence metadata mismatch'))
        data = copy.deepcopy(evidence)
        data['selected_functions'].remove(function(data))
        cases.append((data, 'evidence function mismatch'))
        data = copy.deepcopy(evidence)
        data['selected_functions'].append(copy.deepcopy(function(data)))
        cases.append((data, 'evidence function mismatch'))
        for mutation in ('missing', 'duplicate', 'reorder'):
            data = copy.deepcopy(evidence)
            ops = function(data)['operations']
            index = next(i for i, op in enumerate(ops) if op['addr'] == 0xd000)
            if mutation == 'missing':
                del ops[index]
            elif mutation == 'duplicate':
                ops.insert(index, copy.deepcopy(ops[index]))
            else:
                ops[index], ops[index + 1] = ops[index + 1], ops[index]
            cases.append((data, 'evidence instruction mismatch' if mutation == 'reorder' else 'evidence instruction count mismatch'))
        for field, replacement in (('addr', 0xd001), ('bytes', '00000000'), ('size', 2)):
            data = copy.deepcopy(evidence)
            op = next(op for op in function(data)['operations'] if op['addr'] == 0xd000)
            op[field] = replacement
            cases.append((data, 'evidence instruction mismatch'))
        for data, message in cases:
            changed = json.dumps(data).encode()
            with self.subTest(message=message), patch.object(v, 'read_bounded', side_effect=lambda p, limit: changed if p == v.EVIDENCE else image), \
                 patch.object(v, 'EVIDENCE_SHA256', hashlib.sha256(changed).hexdigest()):
                with self.assertRaisesRegex(ValueError, message):
                    v.verify()

    def test_overlapping_record_starting_before_window_is_not_selected(self):
        import copy
        data = json.loads(v.read_bounded(v.EVIDENCE, 1024 * 1024))
        image = v.read_bounded(v.BIN, 76800)
        function = next(f for f in data['selected_functions'] if f['name'] == 'tsl9_feature_external_cf96')
        op = copy.deepcopy(next(o for o in function['operations'] if o['addr'] == 0xcff4))
        # Deliberately malformed synthetic record: this proves filtering, not
        # the existence of an alternative instruction in the reference image.
        op.update(addr=0xcff2, size=4, bytes='00000000', disasm='synthetic malformed overlap')
        function['operations'].append(op)
        changed = json.dumps(data).encode()
        with patch.object(v, 'read_bounded', side_effect=lambda p, limit: changed if p == v.EVIDENCE else image), \
             patch.object(v, 'EVIDENCE_SHA256', hashlib.sha256(changed).hexdigest()):
            self.assertEqual(v.verify(), 17)

    def test_record_and_bin_cross_checks_even_with_recomputed_pins(self):
        evidence, image = v.read_bounded(v.EVIDENCE, 1024 * 1024), v.read_bounded(v.BIN, 76800)
        data = json.loads(evidence)
        function = next(f for f in data['selected_functions'] if f['name'] == 'tsl9_feature_external_cf96')
        op = next(o for o in function['operations'] if o['addr'] == 0xd004)
        op['disasm'] = 'changed'
        changed = json.dumps(data).encode()
        with patch.object(v, 'read_bounded', side_effect=lambda p, limit: changed if p == v.EVIDENCE else image), \
             patch.object(v, 'EVIDENCE_SHA256', hashlib.sha256(changed).hexdigest()):
            with self.assertRaisesRegex(ValueError, 'evidence instruction mismatch'):
                v.verify()
        altered = bytearray(image)
        altered[0xd004 - v.BASE] ^= 1
        # Metadata also binds the BIN digest; update the in-memory recorded value to
        # reach the independent per-instruction cross-check.
        data = json.loads(evidence)
        digest = hashlib.sha256(altered).hexdigest()
        data['firmware_sha256'] = digest
        changed = json.dumps(data).encode()
        with patch.object(v, 'read_bounded', side_effect=lambda p, limit: changed if p == v.EVIDENCE else bytes(altered)), \
             patch.object(v, 'EVIDENCE_SHA256', hashlib.sha256(changed).hexdigest()), patch.object(v, 'BIN_SHA256', digest):
            with self.assertRaisesRegex(ValueError, 'BIN instruction mismatch'):
                v.verify()


if __name__ == '__main__':
    unittest.main()
