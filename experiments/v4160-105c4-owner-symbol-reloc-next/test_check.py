import contextlib
import io
import hashlib
import os
import pathlib
import tempfile
import struct
import unittest
from unittest.mock import patch
import check
from check import Invalid, check_envelope
from test_decode import fixture

class EnvelopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture()[0]

    def test_snapshot(self):
        self.assertGreater(check_envelope(self.data), 1)

    def test_alignment(self):
        for section, alignment, offset_delta in [(1, 3, 0), (4, 4, 1), (5, 8, 1)]:
            with self.subTest(section=section, alignment=alignment):
                b = bytearray(self.data)
                off = struct.unpack_from('<I', b, 32)[0] + section * 40
                original = struct.unpack_from('<I', b, off + 16)[0]
                struct.pack_into('<I', b, off + 32, alignment)
                struct.pack_into('<I', b, off + 16, original + offset_delta)
                with self.assertRaises(Invalid):
                    check_envelope(b)

    def test_misaligned_address_and_nobits(self):
        for field, value in [(3, 1), (1, 8)]:
            with self.subTest(field=field):
                b = bytearray(self.data)
                off = struct.unpack_from('<I', b, 32)[0] + 4 * 40
                struct.pack_into('<I', b, off + field * 4, value)
                if field == 1:
                    struct.pack_into('<I', b, off + 16, 1)
                with self.assertRaises(Invalid):
                    check_envelope(b)

    def test_missing_file_does_not_disclose_path(self):
        stderr = io.StringIO()
        with patch.object(check, 'PREVIOUS', pathlib.Path('/private/secret/nonexistent')), contextlib.redirect_stderr(stderr):
            self.assertEqual(check.main(), 1)
        self.assertEqual(stderr.getvalue(), 'ERROR: c-original.o: file access error (FileNotFoundError)\n')

    def test_truncated_header(self):
        with self.assertRaises(Invalid):
            check_envelope(self.data[:20])

    def test_section_table_out_of_bounds(self):
        b = bytearray(self.data)
        struct.pack_into('<I', b, 32, len(b) - 2)
        with self.assertRaises(Invalid):
            check_envelope(b)

    def test_section_contents_out_of_bounds(self):
        b = bytearray(self.data)
        off = struct.unpack_from('<I', b, 32)[0]
        struct.pack_into('<I', b, off + 40 + 16, len(b) + 1)
        with self.assertRaises(Invalid):
            check_envelope(b)

    def test_extended_section_count_rejected(self):
        b = bytearray(self.data)
        struct.pack_into('<H', b, 48, 0)
        with self.assertRaises(Invalid):
            check_envelope(b)

class SnapshotReadTests(unittest.TestCase):
    def run_main(self, directory, pins):
        stderr = io.StringIO()
        with patch.object(check, 'PREVIOUS', directory), patch.object(check, 'PINS', pins), \
                contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            status = check.main()
        return status, stderr.getvalue()

    def test_boundary_and_over_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = pathlib.Path(tmp)
            path = directory / 'snapshot.o'
            data = b'x' * check.MAX_SNAPSHOT_BYTES
            path.write_bytes(data)
            pins = {'snapshot.o': hashlib.sha256(data).hexdigest()}
            with patch.object(check, 'decode', return_value={'section_names': [], 'symbols': [], 'relocations': []}) as decode:
                self.assertEqual(self.run_main(directory, pins), (0, ''))
                decode.assert_called_once_with(data)
            with path.open('ab') as stream:
                stream.write(b'x')
            with patch.object(check.hashlib, 'sha256') as digest, patch.object(check, 'decode') as decode:
                self.assertEqual(self.run_main(directory, pins), (1, 'ERROR: snapshot.o: snapshot byte limit exceeded\n'))
                digest.assert_not_called()
                decode.assert_not_called()

    def test_single_bounded_read_and_sanitized_read_error(self):
        stream = unittest.mock.MagicMock()
        stream.__enter__.return_value = stream
        stream.read.side_effect = OSError('private secret path')
        with patch.object(pathlib.Path, 'open', return_value=stream):
            status, error = self.run_main(pathlib.Path('/private'), {'snapshot.o': 'unused'})
        self.assertEqual((status, error), (1, 'ERROR: snapshot.o: file access error (OSError)\n'))
        stream.read.assert_called_once_with(check.MAX_SNAPSHOT_BYTES + 1)

    @unittest.skipIf(os.name == 'nt', 'sparse allocation not guaranteed by truncate on Windows')
    def test_huge_sparse_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = pathlib.Path(tmp)
            path = directory / 'snapshot.o'
            try:
                with path.open('wb') as stream:
                    stream.truncate(1 << 30)
                stat = path.stat()
                if not hasattr(stat, 'st_blocks') or stat.st_blocks * 512 >= stat.st_size:
                    self.skipTest('filesystem does not report sparse allocation')
            except OSError:
                self.skipTest('sparse file unsupported')
            with patch.object(check.hashlib, 'sha256') as digest:
                self.assertEqual(self.run_main(directory, {'snapshot.o': 'unused'}),
                                 (1, 'ERROR: snapshot.o: snapshot byte limit exceeded\n'))
                digest.assert_not_called()

    def test_actual_pinned_snapshots(self):
        status, error = self.run_main(check.PREVIOUS, check.PINS)
        self.assertEqual((status, error), (0, ''))

if __name__ == '__main__':
    unittest.main()
