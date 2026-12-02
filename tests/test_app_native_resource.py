import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('app_audit', ROOT / 'scripts/audit-app-native-resource.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AppResourceAuditTests(unittest.TestCase):
    def test_pin_rejects_changed_and_missing_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tool, header = root / 'clang', root / 'stdint.h'
            tool.write_bytes(b'tool')
            header.write_bytes(b'header')
            pin = {'compiler': {'path': str(tool), 'sha256': audit.sha(tool)},
                   'modes': {'c': {'dependencies': [{'path': str(header), 'sha256': audit.sha(header)}]}}}
            audit.check_pin(pin)
            for path in (tool, header):
                original = path.read_bytes()
                path.write_bytes(original + b'mutation')
                with self.assertRaisesRegex(ValueError, 'pinned input changed'):
                    audit.check_pin(pin)
                path.write_bytes(original)
                path.unlink()
                with self.assertRaisesRegex(ValueError, 'pinned input missing'):
                    audit.check_pin(pin)
                path.write_bytes(original)

    def test_real_tu_replays(self):
        clang = Path(os.environ.get('LOCALAPPDATA', '')) / 'Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe'
        if not clang.is_file():
            self.skipTest('NDK clang unavailable')
        first = audit.measure(clang)
        self.assertEqual(first, audit.measure(clang))
        for mode in ('c', 'cpp'):
            self.assertTrue(any(d['origin'] == 'compiler-resource' for d in first['modes'][mode]['dependencies']))


if __name__ == '__main__':
    unittest.main()
