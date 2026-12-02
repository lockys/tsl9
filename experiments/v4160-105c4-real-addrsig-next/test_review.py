"""Offline synthetic parser/adapter controls; no compiler or target execution."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import runpy
import struct
import unittest
from contextlib import redirect_stdout
from unittest import mock

spec = importlib.util.spec_from_file_location('run', Path(__file__).resolve().with_name('run.py'))
if spec is None or spec.loader is None:
    raise ImportError('unable to load sibling run.py')
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)


def elf(raw=b'\x01\x02\x01'):
    names = b'\0.strtab\0.symtab\0.llvm_addrsig\0alpha\0beta\0'
    symbols = b''.join((struct.pack('<IIIBBH', 0, 0, 0, 0, 0, 0),
                        struct.pack('<IIIBBH', 31, 7, 4, 0x12, 0, 0),
                        struct.pack('<IIIBBH', 37, 11, 8, 0x11, 0, 0)))
    offset = 52 + 4 * 40
    rows = [(0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 3, 0, 0, offset, len(names), 0, 0, 1, 0),
            (9, 2, 0, 0, offset + len(names), len(symbols), 1, 1, 4, 16),
            (17, 0x6fff4c03, 0, 0, offset + len(names) + len(symbols), len(raw), 2, 0, 1, 0)]
    header = struct.pack('<16sHHIIIIIHHHHHH', b'\x7fELF\x01\x01\x01' + bytes(9),
                         1, 243, 1, 0, 0, 52, 1, 52, 0, 0, 40, 4, 1)
    return header + b''.join(struct.pack('<10I', *row) for row in rows) + names + symbols + raw


def setUpModule():
    run.initialize()


class ReviewTests(unittest.TestCase):
    def test_startup_missing_implementation_is_json(self):
        output = io.StringIO()
        with mock.patch.object(Path, 'read_bytes', side_effect=FileNotFoundError('missing implementation')):
            with redirect_stdout(output), self.assertRaises(SystemExit) as exit_code:
                runpy.run_path(str(Path(run.__file__)), run_name='__main__')
        self.assertEqual(exit_code.exception.code, 1)
        self.assertEqual(json.loads(output.getvalue()), {
            'status': 'INCOMPLETE_FAIL_CLOSED',
            'error': 'FileNotFoundError: missing implementation',
        })

    def test_coherent_malformed_dictionary(self):
        original = run.probe.inspect(elf())
        for raw, error in (('80', 'ULEB truncated'),
                           ('8080808010', 'ULEB32 overflow'),
                           ('03', 'addrsig index')):
            obj = copy.deepcopy(original)
            sig = obj['addrsig']
            sec = obj['sections'][sig['section']]
            sig['raw'] = sec['raw'] = raw
            sec['size'] = len(bytes.fromhex(raw))
            if raw == '03':
                sig['entries'] = [dict(sig['entries'][0], offset=0, bytes='03', index=3)]
            with self.subTest(raw=raw), self.assertRaises(ValueError) as caught:
                run.adapter.identities(obj)
            self.assertEqual(str(caught.exception), error)

    def test_independent_ordered_identities(self):
        data = elf()
        digest = hashlib.sha256(data).hexdigest()
        alpha = (digest, 2, 1, ('alpha', 7, 4, 1, 2, 0, 0, ''))
        beta = (digest, 2, 2, ('beta', 11, 8, 1, 1, 0, 0, ''))
        self.assertEqual(run.adapter.identities(run.probe.inspect(data)), (alpha, beta, alpha))

    def test_malformed_elf_bytes(self):
        for raw, error in ((b'\x80', 'ULEB truncated'),
                           (b'\x80\x80\x80\x80\x10', 'ULEB32 overflow'),
                           (b'\x03', 'addrsig index out of bounds')):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, error):
                run.probe.inspect(elf(raw))

    def test_dictionary_controls(self):
        original = run.probe.inspect(elf())
        mutations = (
            lambda o: o['addrsig'].__setitem__('raw', '80'),
            lambda o: o['addrsig']['entries'][0].__setitem__('offset', 2),
            lambda o: o['addrsig']['entries'][0].__setitem__('bytes', '02'),
            lambda o: o['addrsig']['entries'][0].__setitem__('index', 2),
            lambda o: o['addrsig']['entries'][0].__setitem__('numeric_symtab_candidate', {}),
            lambda o: o['sections'][3].__setitem__('raw', '00'),
        )
        for mutation in mutations:
            obj = copy.deepcopy(original)
            mutation(obj)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                run.adapter.identities(obj)


if __name__ == '__main__':
    unittest.main()
