import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_deps', ROOT / 'scripts/scan-native-dependencies.py')
scanner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scanner)


class DependencyTests(unittest.TestCase):
    def test_make_escaping(self):
        self.assertEqual(scanner.parse_depfile('unit.o: a\\ b.h \\\n c.h\n'), ['a b.h', 'c.h'])
        with self.assertRaises(ValueError):
            scanner.parse_depfile('other: a.h')

    def test_native_partial_and_missing_include(self):
        ndk = Path(os.environ.get('LOCALAPPDATA', '')) / 'Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64'
        clang = ndk / 'bin/clang.exe'
        if not clang.is_file():
            self.skipTest('NDK 27.1 Windows clang unavailable')
        real = json.loads((ROOT / 'src/source-build-manifest.json').read_text())
        unit = real['native_units'][0]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'src/native').mkdir(parents=True)
            source = root / unit['curated_unit']
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text('#include "nested.h"\n')
            (source.parent / 'nested.h').write_text('/* fixture */\n')
            (root / 'src/reference').mkdir()
            (root / 'src/reference/ignored.c').write_text('#include "missing.h"\n')
            manifest = {'schema': real['schema'], 'native_units': [unit], 'native_data_units': [],
                        'window': unit, 'opaque': unit, 'code_profiles': real['code_profiles'],
                        'data_profiles': {'fixture': real['code_profiles'][unit['profile']]}}
            manifest['window'] = dict(unit, profile='fixture')
            manifest['opaque'] = dict(unit, profile='fixture')
            (root / 'src/source-build-manifest.json').write_text(json.dumps(manifest))
            report = scanner.collect(root, clang, ndk / 'sysroot', include_fragments=False, include_tx=False)
            self.assertEqual(report['jobs'], 6)
            self.assertIn((source.parent / 'nested.h').relative_to(root).as_posix(), [f['path'] for f in report['files']])
            self.assertTrue(all('/reference/' not in f['path'] for f in report['files']))
            (source.parent / 'nested.h').write_text('#include "../../reference/ignored.c"\n')
            (root / 'src/reference/ignored.c').write_text('/* evidence */\n')
            with self.assertRaisesRegex(ValueError, 'reference source entered'):
                scanner.collect(root, clang, ndk / 'sysroot', include_fragments=False, include_tx=False)
            (source.parent / 'nested.h').unlink()
            with self.assertRaisesRegex(ValueError, 'nested.h'):
                scanner.collect(root, clang, ndk / 'sysroot', include_fragments=False, include_tx=False)

    def test_tx_contract_rejects_builder_and_profile_drift(self):
        scanner.check_tx_contract(ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in scanner.TX_CONTRACT:
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, dest)
            scanner.check_tx_contract(root)
            for name, before, after in [
                ('src/native/tx_candidate/verify.py', '-Oz', '-O0'),
                ('scripts/verify-conditional-tx-storage.py', "'input-counter-data'", "'other-data'"),
                ('scripts/source-build-support.py', "['data_profiles']", "['code_profiles']"),
                ('src/source-build-manifest.json', '-ffreestanding', '-fno-builtin'),
                ('src/native/tx_candidate/verify-linked.py', 'verify.py', 'other.py'),
            ]:
                path = root / name
                original = path.read_bytes()
                self.assertIn(before.encode(), original)
                path.write_bytes(original.replace(before.encode(), after.encode(), 1))
                with self.assertRaisesRegex(ValueError, 'TX/storage build contract changed'):
                    scanner.check_tx_contract(root)
                path.write_bytes(original)
            (root / 'src/native/tx_candidate/verify.py').unlink()
            with self.assertRaisesRegex(ValueError, 'contract missing'):
                scanner.check_tx_contract(root)

    @patch.object(scanner, 'check_tx_contract')  # synthetic manifest, not a real builder
    def test_tx_and_conditional_dependencies(self, _contract):
        ndk = Path(os.environ.get('LOCALAPPDATA', '')) / 'Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64'
        clang = ndk / 'bin/clang.exe'
        if not clang.is_file():
            self.skipTest('NDK 27.1 Windows clang unavailable')
        real = json.loads((ROOT / 'src/source-build-manifest.json').read_text())
        counter = next(u for u in real['native_data_units'] if u['name'] == 'input-counter-data')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tx = root / 'src/native/tx_candidate'
            tx.mkdir(parents=True)
            for part in ('entry', 'valid_body', 'return_leaf', 'conditional_storage'):
                (tx / (part + '.c')).write_text('#include "' + part + '.h"\n')
                (tx / (part + '.h')).write_text('/* fixture */\n')
            data = root / counter['curated_unit']
            data.parent.mkdir(parents=True, exist_ok=True)
            data.write_text('/* fixture */\n')
            manifest = {'schema': real['schema'], 'native_units': [], 'native_data_units': [counter],
                        'window': counter, 'opaque': counter, 'data_profiles': real['data_profiles']}
            (root / 'src/source-build-manifest.json').write_text(json.dumps(manifest))
            report = scanner.collect(root, clang, ndk / 'sysroot', include_fragments=False)
            self.assertEqual(report['jobs'], 14)
            for part in ('entry', 'valid_body', 'return_leaf', 'conditional_storage'):
                self.assertIn('src/native/tx_candidate/' + part + '.h', [x['path'] for x in report['files']])
            (tx / 'valid_body.h').unlink()
            with self.assertRaisesRegex(ValueError, 'valid_body.h'):
                scanner.collect(root, clang, ndk / 'sysroot', include_fragments=False)
            (tx / 'valid_body.h').write_text('/* fixture */\n')
            (root / 'src/reference').mkdir()
            (root / 'src/reference/evidence.h').write_text('/* evidence */\n')
            (tx / 'conditional_storage.h').write_text('#include "../../reference/evidence.h"\n')
            with self.assertRaisesRegex(ValueError, 'reference source entered'):
                scanner.collect(root, clang, ndk / 'sysroot', include_fragments=False)

    def test_fragment_dependencies_and_missing_include(self):
        ndk = Path(os.environ.get('LOCALAPPDATA', '')) / 'Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64'
        clang = ndk / 'bin/clang.exe'
        if not clang.is_file():
            self.skipTest('NDK 27.1 Windows clang unavailable')
        real = json.loads((ROOT / 'src/source-build-manifest.json').read_text())
        unit = real['native_units'][0]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / unit['curated_unit']
            source.parent.mkdir(parents=True)
            source.write_text('/* empty */\n')
            fragment = root / 'src/native/fragment.inc'
            fragment.write_text('#include "fragment-header.h"\n')
            header = fragment.parent / 'fragment-header.h'
            header.write_text('/* fragment dependency */\n')
            manifest = {'schema': real['schema'], 'native_units': [], 'native_data_units': [],
                        'window': unit, 'opaque': unit, 'data_profiles': {'fixture': real['code_profiles'][unit['profile']]}}
            manifest['window'] = dict(unit, profile='fixture')
            manifest['opaque'] = dict(unit, profile='fixture')
            (root / 'src/source-build-manifest.json').write_text(json.dumps(manifest))
            fake = {'scan': lambda text: [], 'inventory': lambda root: [{'path': 'src/native/fragment.inc', 'origin': 'builder-fragment'}]}
            with patch.object(scanner.runpy, 'run_path', return_value=fake):
                report = scanner.collect(root, clang, ndk / 'sysroot', include_tx=False)
                self.assertEqual(report['fragment_sources'], 1)
                self.assertEqual(report['jobs'], 6)
                self.assertIn('src/native/fragment-header.h', [x['path'] for x in report['files']])
                header.unlink()
                with self.assertRaisesRegex(ValueError, 'fragment-header.h'):
                    scanner.collect(root, clang, ndk / 'sysroot', include_tx=False)


if __name__ == '__main__':
    unittest.main()
