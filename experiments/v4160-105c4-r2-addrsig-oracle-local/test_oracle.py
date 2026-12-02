import json
import os
import struct
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import sys
import time
from pathlib import Path

from oracle import decode, inspect_file, read_r2, OracleError


def fixture(entries=b'\x01\x01', count=2):
    names = b'\0.shstrtab\0.strtab\0.symtab\0.llvm_addrsig\0'
    strings = b'\0x\0'
    syms = bytes(16) + b''.join(struct.pack('<IIIBBH', 1, i, 0, 0x10, 0, 0) for i in range(1, count))
    parts = [names, strings, syms, entries]
    data = bytearray(52)
    offsets = []
    for part in parts:
        offsets.append(len(data)); data.extend(part)
    shoff = len(data)
    sections = [(0,)*10,
        (1,3,0,0,offsets[0],len(names),0,0,1,0),
        (11,3,0,0,offsets[1],len(strings),0,0,1,0),
        (19,2,0,0,offsets[2],len(syms),2,1,4,16),
        (27,0x6fff4c03,0,0,offsets[3],len(entries),3,0,1,0)]
    for sec in sections: data.extend(struct.pack('<10I', *sec))
    ident = b'\x7fELF\x01\x01\x01' + bytes(9)
    struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, ident, 1, 243, 1, 0, 0, shoff, 0, 52, 0, 0, 40, 5, 1)
    return data


class Tests(unittest.TestCase):
    def test_repeated_and_multibyte(self):
        result = decode(fixture(b'\x81\x01\x81\x01', 130))
        self.assertEqual([x['index'] for x in result['entries']], [129, 129])

    def test_duplicate_metadata(self):
        data = fixture(count=3)
        symoff = 52 + len(b'\0.shstrtab\0.strtab\0.symtab\0.llvm_addrsig\0') + 3
        data[symoff + 32:symoff + 48] = data[symoff + 16:symoff + 32]
        with self.assertRaisesRegex(OracleError, '^duplicate full symbol metadata$'): decode(data)

    def test_zero_link(self):
        data = fixture(); shoff = struct.unpack_from('<I', data, 32)[0]
        struct.pack_into('<I', data, shoff + 4 * 40 + 24, 0)
        with self.assertRaisesRegex(OracleError, '^addrsig sh_link must reference symtab$'): decode(data)

    def test_corruption(self):
        cases = ((fixture(b'\x80'), 'truncated ULEB32'),
                 (fixture(b'\xff\xff\xff\xff\x10'), 'ULEB32 overflow'),
                 (fixture(b'\x02'), 'addrsig symbol index out of bounds'),
                 (fixture()[:-1], 'section table out of bounds'),
                 (b'bad', 'file size outside bounds'))
        for data, reason in cases:
            with self.subTest(reason=reason), self.assertRaises(OracleError) as caught:
                decode(data)
            self.assertEqual(str(caught.exception), reason)

    def test_symbol_partition_and_section_output(self):
        data = fixture()
        result = decode(data)
        self.assertEqual(len(result['sections']), 5)
        self.assertEqual(result['sections'][4]['link'], 3)
        self.assertEqual(result['symbols'][1]['name_hex'], '78')
        shoff = struct.unpack_from('<I', data, 32)[0]
        struct.pack_into('<I', data, shoff + 3 * 40 + 28, 0)
        with self.assertRaisesRegex(OracleError, '^invalid symtab sh_info$'): decode(data)

    def test_uncertain_r2_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.o'
            data = fixture()
            path.write_bytes(data)
            good = bytes(data).hex().encode()
            results = [(1, good, b''), (0, good, b'error'), (0, good, b' '),
                       (0, good[:-2], b''), (0, good + b'00', b''),
                       (0, b'?' * len(good), b''), (0, b' ' + good, b''),
                       (0, good + b' \n', b''), (0, good + b'\n\n', b'')]
            for result in results:
                with self.subTest(result=result), patch('oracle.read_r2', return_value=result):
                    with self.assertRaises(OracleError): inspect_file(path)
            for suffix in (b'', b'\n', b'\r\n'):
                with patch('oracle.read_r2', return_value=(0, good + suffix, b'')):
                    self.assertEqual(inspect_file(path)['symbol_count'], 2)

    def test_reserved_symbol_indices(self):
        symoff = 52 + len(b'\0.shstrtab\0.strtab\0.symtab\0.llvm_addrsig\0') + 3
        for index in (5, 0xff00, 0xff01, 0xfff0, 0xfff3, 0xfffe, 0xffff):
            data = fixture()
            struct.pack_into('<H', data, symoff + 16 + 14, index)
            with self.subTest(index=index), self.assertRaisesRegex(OracleError, '^unsupported or invalid symbol section index$'): decode(data)
        for index in (0, 4, 0xfff1, 0xfff2):
            data = fixture()
            struct.pack_into('<H', data, symoff + 16 + 14, index)
            self.assertEqual(decode(data)['symbols'][1]['shndx'], index)

    def test_child_output_limits_and_timeout(self):
        popen = subprocess.Popen
        scripts = ["import sys; sys.stdout.buffer.write(b'x'*100000)",
                   "import sys; sys.stderr.buffer.write(b'x'*100000)"]
        for script, reason in zip(scripts, ('r2 stdout exceeded bounds', 'r2 stderr exceeded bounds')):
            def launch(*args, **kwargs):
                return popen([sys.executable, '-c', script], **kwargs)
            with self.subTest(script=script), patch('oracle.subprocess.Popen', side_effect=launch), patch('oracle.R2_TIMEOUT', 10):
                with self.assertRaises(OracleError) as caught:
                    read_r2('unused', 52)
                self.assertEqual(str(caught.exception), reason)

        def launch_sleep(*args, **kwargs):
            return popen([sys.executable, '-c', 'import time; time.sleep(30)'], **kwargs)
        with patch('oracle.subprocess.Popen', side_effect=launch_sleep), patch('oracle.R2_TIMEOUT', 0.3):
            start = time.monotonic()
            with self.assertRaises(OracleError) as caught:
                read_r2('unused', 52)
            self.assertEqual(str(caught.exception), 'r2 timed out')
            self.assertLess(time.monotonic() - start, 15)

    def test_reader_failures(self):
        class BrokenStream:
            def read(self, size):
                raise OSError('synthetic read failure')
            def close(self):
                pass

        class Process:
            stdout = BrokenStream()
            stderr = BrokenStream()
            returncode = 0
            def wait(self, timeout=None):
                return 0
            def kill(self):
                pass

        with patch('oracle.subprocess.Popen', return_value=Process()):
            with self.assertRaises(OracleError) as caught:
                read_r2('unused', 52)
            self.assertEqual(str(caught.exception), 'r2 output read failed')

        popen = subprocess.Popen
        children = []
        def launch_broken(*args, **kwargs):
            proc = popen([sys.executable, '-c', 'import time; time.sleep(30)'], **kwargs)
            children.append(proc)
            stream = proc.stdout
            class LiveBrokenStream:
                def read(self, size):
                    if proc.poll() is not None:
                        raise AssertionError('child exited before read')
                    raise OSError('synthetic read failure')
                def close(self):
                    stream.close()
            proc.stdout = LiveBrokenStream()
            return proc

        with patch('oracle.subprocess.Popen', side_effect=launch_broken), patch('oracle.R2_TIMEOUT', 10):
            start = time.monotonic()
            try:
                with self.assertRaisesRegex(OracleError, '^r2 output read failed$'):
                    read_r2('unused', 52)
                self.assertLess(time.monotonic() - start, 5)
                self.assertIsNotNone(children[0].poll())
            finally:
                if children and children[0].poll() is None:
                    children[0].kill()
                    children[0].wait()

        def launch(*args, **kwargs):
            return popen([sys.executable, '-c', 'pass'], **kwargs)
        with patch('oracle.subprocess.Popen', side_effect=launch), patch('oracle.threading.Thread.is_alive', return_value=True):
            with self.assertRaises(OracleError) as caught:
                read_r2('unused', 52)
            self.assertEqual(str(caught.exception), 'r2 output reader thread did not finish')

    def test_startup_and_close_failures(self):
        popen = subprocess.Popen
        children = []
        def launch(*args, **kwargs):
            proc = popen([sys.executable, '-c', 'import time; time.sleep(30)'], **kwargs)
            children.append(proc)
            return proc
        with patch('oracle.subprocess.Popen', side_effect=launch), patch('oracle.threading.Thread.start', side_effect=RuntimeError('start failed')):
            with self.assertRaisesRegex(OracleError, 'start failed'):
                read_r2('unused', 52)
        self.assertIsNotNone(children[0].poll())
        self.assertTrue(children[0].stdout.closed)
        self.assertTrue(children[0].stderr.closed)

        class Stream:
            def read(self, size): return b''
            def close(self): raise OSError('close failed')
        class Process:
            stdout = Stream()
            stderr = Stream()
            returncode = 0
            def wait(self, timeout=None): return 0
            def kill(self): pass
        with patch('oracle.subprocess.Popen', return_value=Process()):
            with self.assertRaisesRegex(OracleError, 'r2 output close failed'):
                read_r2('unused', 52)

    def test_live_inherited_pipe_handles_fail_closed(self):
        popen = subprocess.Popen
        script = ("import subprocess, sys; "
                  "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(4)']); "
                  "print(p.pid, file=sys.stderr, flush=True)")
        def launch(*args, **kwargs):
            return popen([sys.executable, '-c', script], **kwargs)
        with patch('oracle.subprocess.Popen', side_effect=launch), patch('oracle.R2_TIMEOUT', 10):
            with self.assertRaisesRegex(OracleError, 'r2 output reader thread did not finish'):
                read_r2('unused', 52)
        # Let the synthetic descendant exit so its inherited handles and readers close.
        time.sleep(3)

    def test_cli_synthetic_success_and_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.o'
            cli = Path(__file__).with_name('oracle.py')
            path.write_bytes(fixture())
            result = subprocess.run([sys.executable, '-B', str(cli), str(path)], capture_output=True, timeout=40)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, b'')
            self.assertEqual([e['index'] for e in json.loads(result.stdout)['entries']], [1, 1])
            path.write_bytes(fixture(b'\x80'))
            result = subprocess.run([sys.executable, '-B', str(cli), str(path)], capture_output=True, timeout=40)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, b'')
            self.assertEqual(result.stderr.strip(), b'error: truncated ULEB32')

    def test_r2_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.o'
            path.write_bytes(fixture())
            result = inspect_file(path)
            self.assertEqual([e['index'] for e in result['entries']], [1, 1])
            self.assertEqual(path.read_bytes(), fixture())

if __name__ == '__main__': unittest.main()
