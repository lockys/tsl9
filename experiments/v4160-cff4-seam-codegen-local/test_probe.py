"""Bounded unit tests; synthetic relocation dictionaries are not ELF parsing tests."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('seam_probe', Path(__file__).with_name('probe.py'))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class RelocationGuardTests(unittest.TestCase):
    def test_bounded_read(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.bin'
            path.write_bytes(b'1234')
            self.assertEqual(probe.bounded_read(path, 4), b'1234')
            with self.assertRaisesRegex(ValueError, 'file size limit exceeded'):
                probe.bounded_read(path, 3)
            with self.assertRaises(FileNotFoundError):
                probe.bounded_read(path.with_name('missing'), 4)

    def test_checked_hash_and_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input'
            path.write_bytes(b'abc')
            digest = hashlib.sha256(b'abc').hexdigest()
            self.assertEqual(probe.checked(path, digest, 3), b'abc')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                probe.checked(path, '0' * 64, 3)
            with self.assertRaisesRegex(ValueError, 'file size limit exceeded'):
                probe.checked(path, digest, 2)

    def test_linked_seam_metadata(self):
        seam = {'info': 0x12, 'value': 0xcff4, 'size': 16}
        provider = {'value': 0xa00c}
        section = {'type': 1, 'flags': 6, 'address': 0xcff4, 'size': 16}
        self.assertEqual(probe.validate_linked_seam(seam, provider, section), 0)
        with self.assertRaisesRegex(ValueError, 'link address or section mismatch'):
            probe.validate_linked_seam({**seam, 'info': 0x11}, provider, section)
        with self.assertRaisesRegex(ValueError, 'link address or section mismatch'):
            probe.validate_linked_seam(seam, provider, {**section, 'flags': 0x806})
        with self.assertRaisesRegex(ValueError, 'symbol extent mismatch'):
            probe.validate_linked_seam({**seam, 'size': 17}, provider, section)

    def test_reference_jal(self):
        raw = bytes.fromhex('efd04f81')
        self.assertEqual(probe.decode_reference_jal(raw, 0xcff8), 0xa00c)
        self.assertEqual(probe.decode_reference_jal(bytes.fromhex('ef000000'), 0x1000), 0x1000)
        probe.validate_reference_call(raw)
        with self.assertRaisesRegex(ValueError, 'reference call target mismatch'):
            probe.validate_reference_call(bytes.fromhex('ef000000'))
        vectors = [(bit, 1 << (bit - 20)) for bit in range(21, 31)]
        vectors += [(20, 2048)] + [(bit, 1 << bit) for bit in range(12, 20)] + [(31, -1048576)]
        for instruction_bit, displacement in vectors:
            instruction = (0xef | (1 << instruction_bit)).to_bytes(4, 'little')
            with self.subTest(instruction_bit=instruction_bit):
                self.assertEqual(probe.decode_reference_jal(instruction, 0x200000), 0x200000 + displacement)
        self.assertEqual(probe.decode_reference_jal(bytes.fromhex('eff0ff7f'), 0x200000), 0x2ffffe)
        self.assertEqual(probe.decode_reference_jal(bytes.fromhex('eff0ffff'), 0x200000), 0x1ffffe)
        self.assertEqual(probe.decode_reference_jal(bytes.fromhex('ef105000'), 0x200000), 0x201804)
        self.assertEqual(probe.decode_reference_jal(bytes.fromhex('ef105080'), 0x200000), 0x101804)
        self.assertEqual(probe.decode_reference_jal(bytes.fromhex('ef002000'), 0xfffffffe), 0)
        self.assertEqual(probe.decode_reference_jal(bytes.fromhex('eff0ffff'), 0), 0xfffffffe)
        for invalid in (raw[:3], b'\x00' + raw[1:], bytes([raw[0] & 0x7f]) + raw[1:]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                probe.decode_reference_jal(invalid, 0xcff8)

    def test_anchor_checks_target_even_when_bytes_match(self):
        image = bytearray(76800)
        start = 0xcff4 - 0x8000
        image[start:start + 12] = probe.REFERENCE
        probe.anchor(image)
        altered_reference = probe.REFERENCE[:4] + bytes.fromhex('ef000000') + probe.REFERENCE[8:]
        image[start:start + 12] = altered_reference
        with mock.patch.object(probe, 'REFERENCE', altered_reference):
            with self.assertRaisesRegex(ValueError, 'reference call target mismatch'):
                probe.anchor(image)

    def test_section_relative_offset_and_extent(self):
        seam = {'section': 3, 'value': 8, 'size': 20}
        rel = {'section': 3, 'offset': 20, 'symbol': 'provider', 'type': 19, 'addend': 0}
        self.assertEqual(probe.call_offset([rel], seam, bytes(20)), 12)
        for field, value in [('section', 4), ('symbol', 'other'), ('type', 18), ('addend', 1)]:
            with self.subTest(field=field):
                bad = dict(rel, **{field: value})
                with self.assertRaisesRegex(ValueError, 'zero-addend provider'):
                    probe.call_offset([bad], seam, bytes(20))
        for offset in (7, 21):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, 'call outside'):
                probe.call_offset([dict(rel, offset=offset)], seam, bytes(20))
        with self.assertRaisesRegex(ValueError, 'call outside'):
            probe.call_offset([rel], seam, bytes(19))
        for rels in ([], [rel, rel]):
            with self.assertRaisesRegex(ValueError, 'zero-addend provider'):
                probe.call_offset(rels, seam, bytes(20))

    def test_object_linked_layout(self):
        obj = b'ABCD' + bytes.fromhex('97000000e7800000') + b'EFGH'
        linked = b'ABCD' + bytes.fromhex('97f0ffffe780c000') + b'EFGH'
        probe.validate_layout(obj, linked, 4)
        for invalid in (linked[:-1], b'X' + linked[1:], linked[:-1] + b'X'):
            with self.assertRaisesRegex(ValueError, 'layout mismatch'):
                probe.validate_layout(obj, invalid, 4)
        for position in (4, 5, 8, 9):
            altered = bytearray(linked)
            altered[position] ^= 1
            with self.subTest(position=position), self.assertRaisesRegex(ValueError, 'non-immediate mismatch'):
                probe.validate_layout(obj, altered, 4)
        for start, bit, accepted in ((4, 11, False), (4, 12, True), (8, 19, False), (8, 20, True)):
            altered = bytearray(linked)
            altered[start + bit // 8] ^= 1 << (bit % 8)
            with self.subTest(start=start, bit=bit):
                if accepted:
                    probe.validate_layout(obj, altered, 4)
                else:
                    with self.assertRaisesRegex(ValueError, 'non-immediate mismatch'):
                        probe.validate_layout(obj, altered, 4)
        for offset in (-1, 9):
            with self.assertRaisesRegex(ValueError, 'layout mismatch'):
                probe.validate_layout(obj, linked, offset)

    @unittest.skipUnless(os.environ.get('CFF4_INTEGRATION') == '1', 'requires pinned local toolchain')
    def test_oversized_output_is_fail_closed(self):
        real_read = probe.bounded_read
        for filename in ('candidate.o', 'candidate.elf'):
            with self.subTest(filename=filename):
                seen = []
                def rejecting_read(path, limit):
                    if path.name == filename:
                        seen.append(limit)
                        raise ValueError('synthetic oversized output')
                    return real_read(path, limit)
                stdout = io.StringIO()
                with mock.patch.object(probe, 'bounded_read', rejecting_read), contextlib.redirect_stdout(stdout):
                    self.assertEqual(probe.main(), 2)
                result = json.loads(stdout.getvalue())
                self.assertEqual(seen, [2000000])
                self.assertFalse(result['checks_completed'])
                self.assertIn('synthetic oversized output', result['error'])
                self.assertNotIn('comparison', result)
                self.assertNotIn('linked_hex', result)

    @unittest.skipUnless(os.environ.get('CFF4_INTEGRATION') == '1', 'requires pinned local toolchain')
    def test_cleanup_failure_does_not_publish_observations(self):
        real_temporary_directory = probe.tempfile.TemporaryDirectory

        class FailingCleanup:
            def __init__(self, *args, **kwargs):
                self.inner = real_temporary_directory(*args, **kwargs)

            def __enter__(self):
                return self.inner.__enter__()

            def __exit__(self, kind, value, traceback):
                self.inner.__exit__(kind, value, traceback)
                if kind is None:
                    raise OSError('synthetic cleanup failure')

        stdout = io.StringIO()
        with mock.patch.object(probe.tempfile, 'TemporaryDirectory', FailingCleanup), contextlib.redirect_stdout(stdout):
            self.assertEqual(probe.main(), 2)
        result = json.loads(stdout.getvalue())
        self.assertFalse(result['checks_completed'])
        self.assertIn('synthetic cleanup failure', result['error'])
        for key in ('comparison', 'decoded_call_address', 'negative_controls', 'linked_hex'):
            self.assertNotIn(key, result)

    @unittest.skipUnless(os.environ.get('CFF4_INTEGRATION') == '1', 'requires pinned local toolchain')
    def test_cleanup_error_with_residual_files(self):
        real_temporary_directory = probe.tempfile.TemporaryDirectory
        created = []

        class FailingCleanup:
            def __init__(self, *args, **kwargs):
                self.inner = real_temporary_directory(*args, **kwargs)
                created.append(self.inner)

            def __enter__(self):
                return self.inner.__enter__()

            def __exit__(self, kind, value, traceback):
                if kind is not None:
                    return self.inner.__exit__(kind, value, traceback)
                raise OSError('synthetic cleanup failed before removal')

        stdout = io.StringIO()
        try:
            with mock.patch.object(probe.tempfile, 'TemporaryDirectory', FailingCleanup), contextlib.redirect_stdout(stdout):
                self.assertEqual(probe.main(), 2)
            result = json.loads(stdout.getvalue())
            self.assertFalse(result['checks_completed'])
            self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
            self.assertFalse(result['passed'])
            self.assertIn('synthetic cleanup failed before removal', result['error'])
            self.assertEqual(set(result), {'status', 'passed', 'checks_completed', 'error', 'commands'})
            self.assertEqual(len(created), 1)
            self.assertTrue((Path(created[0].name) / 'candidate.o').is_file())
        finally:
            errors = []
            for directory in created:
                try:
                    directory.cleanup()
                    if Path(directory.name).exists():
                        errors.append(f'residual directory: {directory.name}')
                except OSError as exc:
                    errors.append(str(exc))
            if errors:
                self.fail('; '.join(errors))


if __name__ == '__main__':
    unittest.main()
