import contextlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('toy_observe', HERE / 'observe.py')
observe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observe)


class SandboxTests(unittest.TestCase):
    def test_negative_inputs_never_start_child(self):
        cases = {
            'extra_py': 'temporary directory is not the exact allowlist',
            'extra_pyc': 'temporary directory is not the exact allowlist',
            'cache': 'temporary directory is not the exact allowlist',
            'nested_directory': 'temporary directory is not the exact allowlist',
            'duplicate_allowlist': 'temporary directory is not the exact allowlist',
            'driver_symlink': 'temporary directory is not the exact allowlist',
            'extra_symlink': 'temporary directory is not the exact allowlist',
            'unpinned_driver': 'driver bytes not pinned',
            'nested_import': 'nested or unexpected imports',
        }
        for case, reason in cases.items():
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                nested = (observe.TOY + b'\ndef f():\n import helper\n' +
                          ("open(%r, 'w').write('executed')\n" % str(Path(tmp) / 'sentinel')).encode())
                real_digest = observe.digest

                def fixture(folder, marker):
                    sentinel = ("from pathlib import Path\nPath(%r).write_text('executed')\n" % str(marker)).encode()
                    driver = folder / 'driver.py'
                    if case == 'unpinned_driver':
                        driver.write_bytes(sentinel)
                    elif case == 'nested_import':
                        driver.write_bytes(nested)
                    elif case in ('driver_symlink', 'extra_symlink'):
                        target = folder.parent / 'target.py'
                        target.write_bytes(sentinel)
                        link = driver if case == 'driver_symlink' else folder / 'helper.py'
                        if case == 'driver_symlink':
                            driver.unlink()
                        try:
                            link.symlink_to(target)
                        except (OSError, NotImplementedError) as exc:
                            self.skipTest('symlinks unavailable: ' + str(exc))
                    else:
                        name = {'extra_py': 'json.py', 'extra_pyc': 'json.pyc',
                                'cache': '__pycache__/helper.pyc',
                                'nested_directory': 'nested/helper.py',
                                'duplicate_allowlist': 'driver-copy.py'}[case]
                        extra = folder / name
                        extra.parent.mkdir(parents=True, exist_ok=True)
                        extra.write_bytes(observe.TOY if case == 'duplicate_allowlist' else sentinel)

                # Only the nested-import payload bypasses the pin so that this
                # case actually reaches the AST guard; the toy pin remains checked.
                def digest(data):
                    return observe.TOY_SHA256 if case == 'nested_import' and data == nested else real_digest(data)

                with mock.patch.object(observe.tempfile, 'TemporaryDirectory', return_value=contextlib.nullcontext(tmp)), \
                     mock.patch.object(observe, 'digest', side_effect=digest), \
                     mock.patch.object(observe.subprocess, 'run') as run, \
                     mock.patch.object(observe.subprocess, 'Popen') as popen:
                    with self.assertRaises(ValueError) as error:
                        observe.experiment(_fixture=fixture)
                    self.assertEqual(str(error.exception), reason)
                    run.assert_not_called()
                    popen.assert_not_called()
                    self.assertFalse((Path(tmp) / 'sentinel').exists())

    def test_entry_in_both_modes(self):
        for flags, expected in (([], 0), (['-O'], 1)):
            proc = subprocess.run([sys.executable, '-I', '-B', *flags, str(HERE / 'observe.py')], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertEqual(proc.stderr, '')
            report = json.loads(proc.stdout)
            self.assertFalse(report['passed'])
            self.assertFalse(report['approved'])
            self.assertFalse(report['real_generator_executed'])
            self.assertTrue(report['prototype_passed'], report)
            self.assertEqual(report['toy']['child']['optimize'], expected)
            self.assertTrue(all(report['toy']['checks'].values()))


if __name__ == '__main__':
    unittest.main()
