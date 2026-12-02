"""Snapshot regression tests; no compiler or target execution."""
import ast
from pathlib import Path
import tempfile
import unittest

source = Path(__file__).with_name('verify.py').read_text(encoding='utf-8')
tree = ast.parse(source)
functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name in ('need', 'snapshot', 'check_snapshot', 'mutation_cases',
                               'write_sources', 'check_sources')]
namespace = {}
exec(compile(ast.fix_missing_locations(ast.Module(body=functions, type_ignores=[])),
             'verify.py', 'exec'), namespace)


class SnapshotTests(unittest.TestCase):
    def test_changed_origin_fails_and_captured_bytes_stay_fixed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            paths = [root / name for name in ('model.c', 'model.h', 'test.c', 'helper.py')]
            for p in paths:
                p.write_bytes(p.name.encode())
            pins = namespace['snapshot'](paths)
            for p in paths:
                old = p.read_bytes()
                p.write_bytes(b'changed')
                self.assertEqual(pins[p], old)
                with self.assertRaisesRegex(RuntimeError, 'origin snapshot changed'):
                    namespace['check_snapshot'](pins)
                p.write_bytes(old)
            namespace['check_snapshot'](pins)

    def test_written_compiler_inputs_preserve_crlf_for_every_case(self):
        origin = Path(__file__).with_name('model.c').read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
        test = b'test\r\nbytes\r\n'
        header = b'header\r\nbytes\r\n'
        original = b'original\r\nbytes\r\n'
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for filename in ('model.c', 'model.cpp'):
                for mutation in [None] + namespace['mutation_cases']():
                    expected_model = origin
                    if mutation:
                        _, old, new = mutation
                        self.assertEqual(origin.count(old.encode()), 1)
                        expected_model = origin.replace(old.encode(), new.encode())
                    expected = namespace['write_sources'](root / filename, origin, test, header, original, mutation)
                    self.assertEqual(expected, {root / filename: expected_model, root / 'test.c': test,
                                                root / 'model.h': header, root / 'original.h': original})
                    for path, data in expected.items():
                        self.assertEqual(path.read_bytes(), data)
                    namespace['check_sources'](expected)
                    for path, data in expected.items():
                        path.write_bytes(data + b'changed')
                        with self.assertRaisesRegex(RuntimeError, 'compiler input changed'):
                            namespace['check_sources'](expected)
                        path.write_bytes(data)

    def test_nonunique_or_missing_anchor_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / 'model.c'
            for model in (b'no anchor\r\n', b'0x188u\r\n0x188u\r\n'):
                with self.assertRaisesRegex(RuntimeError, 'mutation anchor address'):
                    namespace['write_sources'](src, model, b'', b'', b'', namespace['mutation_cases']()[0])


if __name__ == '__main__':
    unittest.main()
