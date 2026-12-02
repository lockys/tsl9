import base64
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('closure', Path(__file__).with_name('run.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ParserGuardTests(unittest.TestCase):
    def test_windows_and_continuation(self):
        target, deps = m.parse_depfile(b'C:/work/out.o: C:/a\\ b/source.c \\\r\n C:\\sdk\\include\\stdint.h\n')
        self.assertEqual(target, 'C:/work/out.o')
        self.assertEqual(deps, ['C:/a b/source.c', r'C:\sdk\include\stdint.h'])

    def test_ambiguous_windows_escapes_fail_closed(self):
        for path in (br'C:\dir\ file.h', br'C:\ file.h', br'C:\dir\#file.h',
                     br'C:\dir\\file.h', br'rel\dir\ file.h'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                m.parse_depfile(b'out.o: ' + path + b'\n')
        self.assertEqual(m.parse_depfile(b'out.o: C:/dir/a\\ b.h\n')[1], ['C:/dir/a b.h'])

    def test_bad_rules(self):
        for raw in (b'', b'a: b', b'a: b\nc: d\n', b'a b: c\n', b'a: $(x)\n', b'a: b # x\n', b'a: b\\\n', b'a:\n'):
            with self.subTest(raw=raw), self.assertRaises((ValueError, UnicodeError)):
                m.parse_depfile(raw)

    def test_allowlist_and_pin_mutations(self):
        with tempfile.TemporaryDirectory(prefix='closure test ') as tmp:
            d = Path(tmp)
            target, src, header, extra = [d / n for n in ('out.o', 'source.c', 'stdint.h', 'extra.h')]
            for p in (target, src, header, extra):
                p.write_bytes(p.name.encode())
            def escape(p):
                return str(p).replace('\\', '/').replace(' ', r'\ ')
            def rule(*paths):
                return (escape(target) + ': ' + ' '.join(map(escape, paths)) + '\n').encode()
            m.validate(rule(src, header), d, target, [src, header])
            for paths in ((src,), (src, header, extra), (src, header, header), (src, d / 'missing.h')):
                with self.subTest(paths=paths), self.assertRaises((ValueError, OSError)):
                    m.validate(rule(*paths), d, target, [src, header])
            pins = {header: m.sha(header.read_bytes())}
            m.check_pins(pins)
            header.write_bytes(b'mutated')
            with self.assertRaises(ValueError):
                m.check_pins(pins)
            pins[extra] = 'wrong'
            pins[d / 'missing'] = 'wrong'
            with self.assertRaises(ValueError) as caught:
                m.check_pins(pins)
            for p in pins:
                self.assertIn(str(p), str(caught.exception))


class OrchestrationTests(unittest.TestCase):
    def test_cleanup_failure_preserves_primary(self):
        for primary in (True, False):
            report = {}
            temp = SimpleNamespace(name='temporary', cleanup=lambda: (_ for _ in ()).throw(OSError('cleanup failed')))
            with self.subTest(primary=primary), patch.object(m.tempfile, 'TemporaryDirectory', return_value=temp):
                with self.assertRaisesRegex(ValueError if primary else OSError, 'primary failed' if primary else 'cleanup failed'):
                    with m.workspace(report):
                        if primary:
                            raise ValueError('primary failed')
                self.assertIn('cleanup failed', report['cleanup_error'])

    @unittest.skipUnless(os.name == 'nt' and m.CLANG.is_file(), 'pinned Windows Clang unavailable')
    def test_real_pinned_clang_in_workspace_with_spaces(self):
        report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'cases': []}
        m.run(report)
        self.assertEqual(report['status'], 'PASS')
        self.assertIn(' ', report['workspace'])
        self.assertEqual(len(report['cases']), 6)
        for case in report['cases']:
            self.assertEqual(case['exit'], 0)
            self.assertIn('\\ ', base64.b64decode(case['depfile_base64']).decode())
            self.assertNotIn('\\', case['argv'][case['argv'].index('-c') + 1])

    def test_primary_and_post_pin_errors_are_both_preserved(self):
        for failure in ('compiler', 'timeout', 'post-pin', 'compiler-no-depfile', 'invalid-utf8'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                source = root / 'src/native/receive/feature_state_records.c'
                leaf = root / 'experiments/v4160-new-leaf-turn/leaf.c'
                manifest = root / 'src/source-build-manifest.json'
                for p in (source, leaf, manifest):
                    p.parent.mkdir(parents=True, exist_ok=True)
                source.write_bytes(m.BLOCK)
                leaf.write_bytes(b'leaf')
                manifest.write_text(json.dumps({'code_profiles': {'queue-consumer-a0-a5': {'c': [], 'cpp': []}}}))
                pins = {source: m.sha(source.read_bytes())}
                report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'cases': []}

                def compile_failure(*args, **kwargs):
                    if failure != 'invalid-utf8':
                        source.write_bytes(b'mutated')
                    if failure != 'compiler-no-depfile':
                        argv = args[0]
                        raw = b'out.o: invalid\xff.h\n' if failure == 'invalid-utf8' else b'partial depfile\x00'
                        Path(argv[argv.index('-MF') + 1]).write_bytes(raw)
                    if failure == 'timeout':
                        raise subprocess.TimeoutExpired(args[0], 90, output=b'partial')
                    return SimpleNamespace(returncode=0 if failure in ('post-pin', 'invalid-utf8') else 1, stdout=b'', stderr=b'failed')

                validate = m.validate

                def validate_with_mutation(*args):
                    source.write_bytes(b'mutated')
                    return validate(*args)

                with patch.object(m, 'validate', side_effect=validate_with_mutation), \
                     patch.object(m, 'ROOT', root), patch.object(m, 'PINS', pins), \
                     patch.object(m, 'os', SimpleNamespace(name='nt', environ={})), \
                     patch.object(m.subprocess, 'run', side_effect=compile_failure):
                    error = subprocess.TimeoutExpired if failure == 'timeout' else (UnicodeDecodeError if failure == 'invalid-utf8' else ValueError)
                    with self.assertRaises(error) as caught:
                        m.run(report)
                self.assertIn('pin mismatch', report['post_pin_errors'][0])
                self.assertEqual(report['status'], 'INCOMPLETE_FAIL_CLOSED')
                expected = ('timed out' if failure == 'timeout' else 'utf-8' if failure == 'invalid-utf8'
                            else 'pin mismatch' if failure == 'post-pin' else 'compiler failed')
                self.assertIn(expected, str(caught.exception).lower())
                self.assertEqual(len(report['cases']), 1)
                if failure == 'compiler-no-depfile':
                    self.assertIn('depfile_error', report['cases'][0])
                else:
                    expected_raw = b'out.o: invalid\xff.h\n' if failure == 'invalid-utf8' else b'partial depfile\x00'
                    self.assertEqual(base64.b64decode(report['cases'][0]['depfile_base64']), expected_raw)


if __name__ == '__main__':
    unittest.main()
