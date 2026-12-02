#!/usr/bin/env python3
"""Offline tests: real compiler/linker and negative cases in both Python modes."""
import ast
import json
import importlib.util
import os
from pathlib import Path
import py_compile
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent


def verifier():
    mod = types.ModuleType('verification')
    mod.__file__ = str(HERE/'verify.py')
    exec(compile((HERE/'verify.py').read_bytes(), 'verify.py', 'exec'), mod.__dict__)
    return mod


def copy_pinned(dest, mod):
    verify = dest/'experiments'/HERE.name/'verify.py'
    verify.parent.mkdir(parents=True)
    shutil.copyfile(HERE/'verify.py', verify)
    for name, relative in mod.INPUT_PATHS.items():
        target = dest/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(mod.ROOT/relative, target)
    return verify


class Tests(unittest.TestCase):
    def test_unexpected_arguments_rejected_before_run(self):
        mod = verifier()
        for arg in ('--help', '--unknown', 'input.bin'):
            with self.subTest(arg=arg), mock.patch.object(sys, 'argv', ['verify.py', arg]), \
                    mock.patch.object(mod, 'run', side_effect=AssertionError('run called')), \
                    mock.patch.object(sys, 'stdout') as out, mock.patch.object(sys, 'stderr') as err:
                self.assertEqual(mod.main(), 1)
                out.write.assert_not_called()
                self.assertIn('no arguments supported', ''.join(c.args[0] for c in err.write.call_args_list))

    def test_real_replay_with_nonempty_stdin(self):
        p = subprocess.run([sys.executable, '-I', '-B', *(['-O'] if not __debug__ else []), str(HERE/'verify.py')],
                           input=b'poisoned stdin\n', stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        self.assertEqual(p.returncode, 0, p.stderr.decode('utf8', 'replace'))
        result = json.loads(p.stdout)
        self.assertTrue(result['passed'])
        self.assertEqual(result['extra_clang_flags'], ['--no-default-config', '-nostdinc', '-isystem', '<temporary include>', '-H'])
        self.assertEqual([m['mode'] for m in result['modes']], ['c', 'cpp'])
        for m in result['modes']:
            self.assertEqual(sum(s['matched'] for s in m['sections']), 18)
            self.assertEqual(m['negatives'], ['missing-provider nonzero', 'wrong-address', 'BIN-byte',
                                              'real-ET_REL-relocation', 'real-final-empty-ABS',
                                              'real-final-named-ABS', 'real-final-named-undefined',
                                              'real-final-SHT_DYNAMIC', 'real-final-provider-section-address',
                                              'real-final-entry-zero', 'real-final-entry-provider',
                                              'real-caller-symbol-value', 'real-caller-section-flags', 'real-final-global-FILE-ABS',
                                              'real-final-jal-target', 'real-final-PT_LOAD', 'real-caller-duplicate-section',
                                              'real-caller-weak-provider', 'real-final-header-version', 'real-final-header-size',
                                              'real-final-section-zero', 'real-final-section-names-type', 'real-final-symbol-strings-type'])
            self.assertEqual(m['positives'], ['real-final-FILE-ABS'])

    def test_relative_ndk_path_resolved_before_temporary_cwd(self):
        env = os.environ.copy()
        try:
            env['TSL9_NDK_BIN'] = os.path.relpath(Path(env['TSL9_NDK_BIN']).resolve(), HERE)
        except ValueError:
            self.skipTest('relative path between different drives is unavailable')
        p = subprocess.run([sys.executable, '-I', '-B', *(['-O'] if not __debug__ else []), str(HERE/'verify.py')],
                           cwd=HERE, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        self.assertEqual(p.returncode, 0, p.stderr.decode('utf8', 'replace'))
        self.assertTrue(json.loads(p.stdout)['passed'])

    def test_each_input_hash_rejects_actual_file_change(self):
        with tempfile.TemporaryDirectory() as t:
            dest = Path(t)
            mod = verifier()
            verify = copy_pinned(dest, mod)
            (dest/'unrelated').write_bytes(b'extra')
            (dest/'__pycache__').mkdir()
            for name in mod.PINS:
                f = dest/mod.INPUT_PATHS[name]
                original = f.read_bytes()
                f.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
                p = subprocess.run([sys.executable, '-I', '-B', *(['-O'] if not __debug__ else []), str(verify)],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
                self.assertNotEqual(p.returncode, 0, f.name)
                self.assertIn(b'SHA-256 mismatch', p.stderr)
                self.assertEqual(p.stdout, b'')
                f.write_bytes(original)

    def test_stale_pyc_and_immutable_checked_source(self):
        mod = verifier()
        with tempfile.TemporaryDirectory() as t:
            dest = Path(t)
            verify = copy_pinned(dest, mod)
            self.assertFalse((verify.parent/'inputs').exists())
            source = dest/mod.INPUT_PATHS['elf32.py']
            original = source.read_bytes()
            marker = dest/'executed'
            payload = ("from pathlib import Path\nPath(%r).write_text('executed')\n" % str(marker)).encode()
            self.assertLess(len(payload), len(original))
            source.write_bytes(payload + b' ' * (len(original) - len(payload)))
            stamp = source.stat().st_mtime_ns
            cache = Path(importlib.util.cache_from_source(str(source), optimization='1' if not __debug__ else ''))
            py_compile.compile(str(source), cfile=str(cache), doraise=True,
                               optimize=1 if not __debug__ else 0,
                               invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
            source.write_bytes(original)
            os.utime(source, ns=(stamp, stamp))
            self.assertEqual((int(source.stat().st_mtime), source.stat().st_size),
                             (stamp // 1_000_000_000, len(original)))
            # Positive control: the same interpreter and flags really accept this cache.
            flags = ['-I', '-B', *(['-O'] if not __debug__ else [])]
            code = "import importlib.util,sys; s=importlib.util.spec_from_file_location('elf32',sys.argv[1]); s.loader.exec_module(importlib.util.module_from_spec(s))"
            control = subprocess.run([sys.executable, *flags, '-c', code, str(source)],
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
            self.assertEqual(control.returncode, 0, control.stderr.decode('utf8', 'replace'))
            self.assertTrue(marker.exists())
            marker.unlink()
            (dest/'extra-file').write_bytes(b'ignored')
            (dest/'extra-directory').mkdir()
            p = subprocess.run([sys.executable, *flags, str(verify)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
            self.assertEqual(p.returncode, 0, p.stderr.decode('utf8', 'replace'))
            self.assertTrue(json.loads(p.stdout)['passed'])
            self.assertFalse(marker.exists())
            self.assertEqual(source.read_bytes(), original)

            # After the hash check, replace the on-disk source. The real replay must
            # compile the checked immutable bytes, not reopen or import the source.
            mod.ROOT = dest
            checked = mod.checked
            read_bytes = Path.read_bytes
            seen = []
            paths = {dest/relative: name for name, relative in mod.INPUT_PATHS.items()}
            def guarded_read(path):
                if path in paths:
                    seen.append(paths[path])
                return read_bytes(path)
            def swap_after_check(path, digest):
                data = checked(path, digest)
                if path == source:
                    source.write_bytes(payload)
                return data
            with mock.patch.object(Path, 'read_bytes', guarded_read), mock.patch.object(mod, 'checked', swap_after_check):
                result = mod.run()
            self.assertEqual(seen, list(mod.PINS))
            self.assertEqual([m['mode'] for m in result], ['c', 'cpp'])
            self.assertEqual(source.read_bytes(), payload)
            self.assertFalse(marker.exists())

    def test_default_clang_config_search(self):
        mod = verifier()
        ndk_bin = Path(os.environ['TSL9_NDK_BIN'])
        manifest = json.loads((mod.ROOT/mod.INPUT_PATHS['source-build-manifest.json']).read_bytes())
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)/'clone'
            bindir = root/'bin'; bindir.mkdir(parents=True)
            include = root/'lib/clang/18/include'
            include.mkdir(parents=True)
            (include/'stdint.h').write_bytes(mod.checked(
                ndk_bin.parent/'lib/clang/18/include/stdint.h', mod.TOOLS['stdint.h']))
            mod.checked(include/'stdint.h', mod.TOOLS['stdint.h'])
            for dll in ndk_bin.glob('*.dll'):
                shutil.copyfile(dll, bindir/dll.name)
            copied = bindir/'clang.exe'
            copied.write_bytes(mod.checked(ndk_bin/'clang.exe', mod.TOOLS['clang.exe']))
            source = root/'probe.c'
            source.write_text('#include <stdint.h>\n#ifdef POISON_CONFIG\n#error synthetic config loaded\n#endif\nuint32_t probe;\n', encoding='ascii')
            # Clang normalizes the profile target to riscv32-unknown-unknown-elf.
            # Test the target+driver and driver-only searches independently.
            for config_name in ('riscv32-unknown-unknown-elf-clang.cfg', 'clang.cfg'):
                config = bindir/config_name
                config.write_text('-DPOISON_CONFIG=1\n', encoding='ascii')
                try:
                    for mode in ('c', 'cpp'):
                        flags = manifest['code_profiles']['queue-consumer-a0-a5'][mode]
                        obj = root/(mode+'.o')
                        args = [*flags, '-nostdinc', '-isystem', include, '-c', source, '-o', obj]
                        # Do not let PATH supply DLLs from the original installation.
                        with mock.patch.dict(os.environ, {'PATH': ''}):
                            trace = mod.tool(copied, [*args, '-###'], root)
                            self.assertIn(('Configuration file: '+str(config).replace('\\', '/')).encode(), trace.stderr)
                            failed = mod.tool(copied, args, root, False)
                            self.assertIn(b'error: synthetic config loaded', failed.stderr)
                            self.assertFalse(obj.exists())
                            p = mod.tool(copied, ['--no-default-config', *args], root)
                        self.assertEqual(p.stderr, b'')
                        self.assertTrue(obj.is_file())
                        obj.unlink()
                finally:
                    config.unlink()

    def test_verifier_clang_exact_argv(self):
        mod = verifier()
        tree = ast.parse((HERE/'verify.py').read_bytes())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'tool']
        clang_calls = [n for n in calls if isinstance(n.args[0], ast.Name) and n.args[0].id == 'clang']
        self.assertEqual(len(clang_calls), 1)
        self.assertTrue(all(isinstance(n.args[0], ast.Name) and n.args[0].id in ('clang', 'lld') for n in calls))
        self.assertIsInstance(clang_calls[0].args[1], ast.List)
        self.assertEqual(ast.literal_eval(clang_calls[0].args[1].elts[0]), '--no-default-config')
        manifest = json.loads((mod.ROOT/mod.INPUT_PATHS['source-build-manifest.json']).read_bytes())
        real_run = subprocess.run
        observed = []
        def capture(argv, **kwargs):
            if Path(argv[0]).name == 'clang.exe':
                observed.append((argv, Path(kwargs['cwd'])))
            return real_run(argv, **kwargs)
        with mock.patch.object(mod.subprocess, 'run', side_effect=capture):
            mod.run()
        self.assertEqual(len(observed), 4)
        for (argv, d), (mode, label) in zip(observed, ((m, s) for m in ('c', 'cpp') for s in ('caller', 'provider'))):
            expected = [str(Path(os.environ['TSL9_NDK_BIN']).resolve()/'clang.exe'), '--no-default-config',
                        *manifest['code_profiles']['queue-consumer-a0-a5'][mode], '-nostdinc', '-isystem',
                        str(d/'include'), '-H', '-c', str(d/(label+'.c')), '-o', str(d/(label+'.o'))]
            self.assertEqual(argv, expected)

    def test_tool_stdin_is_devnull_and_hash_checked_twice(self):
        mod = verifier()
        fake = types.SimpleNamespace(returncode=0, stderr=b'', stdout=b'')
        with mock.patch.object(mod, 'checked') as checked, mock.patch.object(mod.subprocess, 'run', return_value=fake) as proc:
            mod.tool(Path('clang.exe'), ['-c'], HERE)
            self.assertIs(proc.call_args.kwargs['stdin'], subprocess.DEVNULL)
            self.assertEqual(checked.call_count, 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
