import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
# Compile the actual source bytes, never import a possibly stale .pyc.
ns = {'__file__': str(HERE / 'probe.py'), '__name__': 'leaf_probe_test'}
exec(compile((HERE / 'probe.py').read_bytes(), ns['__file__'], 'exec'), ns)


class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reports = []
        for flags in ([], ['-O']):
            p = subprocess.run([sys.executable, '-B', *flags, str(HERE / 'probe.py')],
                               capture_output=True, text=True, timeout=180)
            if p.returncode != 1:
                raise RuntimeError('wrong probe exit: ' + str(p.returncode) + p.stderr)
            report = json.loads(p.stdout)
            if not report.get('checks_passed'):
                raise RuntimeError('probe failed: ' + repr(report))
            cls.reports.append(report)

    def test_full_profiles_and_real_objects(self):
        manifest = json.loads(ns['snapshots']()['manifest'])['code_profiles']['queue-consumer-a0-a5']
        for report in self.reports:
            self.assertEqual(report['status'], 'INCOMPLETE_FAIL_CLOSED')
            self.assertFalse(report['passed'])
            self.assertEqual(report['formal_profile'], manifest)
            self.assertEqual(len(report['cases']), 6)
            self.assertEqual(report['reference']['bytes_hex'], ns['EXPECTED'].hex())
            self.assertEqual(set(report['formal_vs_legacy']), {'c', 'cpp'})
            for comparison in report['formal_vs_legacy'].values():
                self.assertEqual(comparison, {
                    'object_bytes_equal': True,
                    'candidate_bytes_equal': True,
                    'section_metadata_and_bytes_equal': True,
                    'symbol_metadata_equal': True,
                    'relocations_equal': True,
                    'addrsig_equal': True,
                })
            for lang in ('c', 'cpp'):
                formal = report['cases'][lang + '_formal']
                legacy = report['cases'][lang + '_legacy']
                neg = report['cases'][lang + '_formal_eq5']
                self.assertEqual(formal['flags'], manifest[lang])
                self.assertNotEqual(formal['flags'], legacy['flags'])
                self.assertEqual(formal['candidate_bytes'], legacy['candidate_bytes'])
                self.assertEqual(neg['candidate_bytes'], '034535006d15133515008280')
                self.assertEqual(neg['rejected'], 'leaf bytes differ')
                for case in (formal, legacy, neg):
                    self.assertEqual(case['command']['exit'], 0)
                    self.assertEqual(case['elf']['relocations'], [])
                    self.assertEqual(case['elf']['addrsig'][0]['symbol_names'], [ns['NAME']])
                    self.assertEqual(case['elf']['header']['machine'], 243)

    def test_actual_commands_and_objects_independently(self):
        root = HERE.parents[1]
        manifest_bytes = (root / 'src/source-build-manifest.json').read_bytes()
        self.assertEqual(hashlib.sha256(manifest_bytes).hexdigest(), '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739')
        profiles = json.loads(manifest_bytes)['code_profiles']['queue-consumer-a0-a5']
        binary = (root / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
        self.assertEqual(hashlib.sha256(binary).hexdigest(), '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667')
        window = binary[0x105c4 - 0x8000:0x105d0 - 0x8000]
        self.assertEqual(len(window), 12)
        source = (root / 'experiments/v4160-new-leaf-turn/leaf.c').read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(), 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff')
        observed = {}
        real_subprocess = subprocess.run

        def capture(cmd, *args, **kwargs):
            # Observe the actual subprocess boundary, not probe's self-reported argv.
            result = real_subprocess(cmd, *args, **kwargs)
            if '-c' in cmd:
                self.assertEqual(result.returncode, 0)
                self.assertEqual(Path(cmd[-3]).read_bytes(), source)
                obj = Path(cmd[-1]).read_bytes()
                header = struct.unpack_from('<16sHHIIIIIHHHHHH', obj)
                self.assertEqual(header[0][:7], b'\x7fELF\x01\x01\x01')
                rows = [struct.unpack_from('<10I', obj, header[6] + i * header[11]) for i in range(header[12])]
                strings = rows[header[13]]
                names = obj[strings[4]:strings[4] + strings[5]]
                leaves = [row for row in rows if names[row[0]:].split(b'\0', 1)[0] == b'.leaf']
                self.assertEqual(len(leaves), 1)
                leaf = leaves[0]
                self.assertEqual(len(obj[leaf[4]:leaf[4] + leaf[5]]), leaf[5])
                label = Path(cmd[-1]).stem
                self.assertNotIn(label, observed)
                observed[label] = (list(cmd), obj[leaf[4]:leaf[4] + leaf[5]])
            return result

        with mock.patch('subprocess.run', side_effect=capture):
            report = ns['run']()

        def check_report(r):
            labels = {lang + '_' + profile for lang in ('c', 'cpp') for profile in ('formal', 'legacy', 'formal_eq5')}
            self.assertEqual(set(observed), labels)
            self.assertEqual(set(r['cases']), labels)
            self.assertEqual(r['reference']['bytes_hex'], window.hex())
            self.assertEqual(r['formal_profile'], profiles)
            for lang, language, standard in [('c', 'c', 'c11'), ('cpp', 'c++', 'c++17')]:
                legacy = ['--target=riscv32-unknown-elf', '-x', language, '-std=' + standard,
                          '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding',
                          '-fno-stack-protector', '-fno-pic', '-Oz']
                self.assertNotEqual(profiles[lang], legacy)
                for profile in ('formal', 'legacy', 'formal_eq5'):
                    label = lang + '_' + profile
                    case = r['cases'][label]
                    actual, actual_bytes = observed[label]
                    flags = legacy if profile == 'legacy' else profiles[lang]
                    additions = ['-Dleaf=tsl9_feature_state_records_provider_105c4', '-nostdinc']
                    if profile == 'formal_eq5':
                        additions.append('-DNEGATIVE')
                    self.assertEqual(hashlib.sha256(Path(actual[0]).read_bytes()).hexdigest(),
                                     '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6')
                    self.assertEqual(actual[1:-4], flags + additions)
                    self.assertEqual(actual[-4], '-c')
                    self.assertEqual(actual[-2], '-o')
                    self.assertEqual(Path(actual[-3]).name, 'leaf.c')
                    self.assertEqual(Path(actual[-1]).name, label + '.o')
                    self.assertEqual(case['argv'], actual)
                    self.assertEqual(case['flags'], flags)
                    self.assertEqual(case['additional_flags'], additions)
                    self.assertEqual(case['candidate_bytes'], actual_bytes.hex())
                    if profile == 'formal_eq5':
                        self.assertNotEqual(actual_bytes, window)
                    else:
                        self.assertEqual(actual_bytes, window)
                        self.assertIs(case['matches_bin_window'], True)

        check_report(report)
        # An internally consistent lie that labels legacy argv/flags as formal must fail.
        fake = copy.deepcopy(report)
        for lang in ('c', 'cpp'):
            formal, legacy = fake['cases'][lang + '_formal'], fake['cases'][lang + '_legacy']
            formal['flags'] = legacy['flags'][:]
            formal['argv'] = legacy['argv'][:-1] + [formal['argv'][-1]]
        with self.assertRaises(AssertionError):
            check_report(fake)
        fake = copy.deepcopy(report)
        fake['cases']['c_formal']['candidate_bytes'] = '00' * 12
        with self.assertRaises(AssertionError):
            check_report(fake)

    def test_components_and_contamination(self):
        elf = self.reports[0]['cases']['c_formal']['elf']
        def reject(mutator, message):
            bad = copy.deepcopy(elf)
            mutator(bad)
            with self.assertRaisesRegex(ValueError, '^' + message + '$'):
                ns['validate'](bad, ns['EXPECTED'])
        reject(lambda x: x['sections'].pop(), 'section inventory')
        reject(lambda x: x['sections'].append(copy.deepcopy(x['sections'][0])), 'section inventory')
        reject(lambda x: x['symbols'].clear(), 'leaf symbol')
        reject(lambda x: x['addrsig'].clear(), 'addrsig contamination')
        reject(lambda x: x['addrsig'][0]['symbol_names'].append('foreign'), 'addrsig contamination')
        reject(lambda x: x['symbols'].append({'bind': 1, 'name': 'foreign'}), 'symbol contamination')
        reject(lambda x: next(s for s in x['sections'] if s['name'] == '.text').update(size=1), 'allocatable contamination')
        reject(lambda x: next(s for s in x['sections'] if s['name'] == '.leaf').update(bytes_hex='00'*12), 'leaf bytes differ')
        reject(lambda x: next(s for s in x['sections'] if s['name'] == '.comment').update(type=4), 'relocation contamination')
        with self.assertRaisesRegex(ValueError, 'ELF bounds'):
            ns['inspect'](b'\x7fELF')

    def test_identity_and_missing_input_fail_closed(self):
        data = ns['snapshots']()
        for key, (_, digest) in ns['PINS'].items():
            with self.assertRaisesRegex(ValueError, 'pin mismatch'):
                ns['pinned'](data[key] + b'pollution', digest, key)
        wrong_candidate = (ns['ROOT'] / 'experiments/v4160-105c4-formal-transform-proof/leaf.c').read_bytes()
        with self.assertRaisesRegex(ValueError, 'candidate pin mismatch'):
            ns['pinned'](wrong_candidate, ns['PINS']['candidate'][1], 'candidate')
        with tempfile.TemporaryDirectory(dir=HERE) as t:
            with mock.patch.dict(ns, {'CLANG': Path(t) / 'missing-clang.exe'}):
                with mock.patch('sys.stdout', new_callable=__import__('io').StringIO) as out:
                    self.assertEqual(ns['main'](), 1)
                    self.assertFalse(json.loads(out.getvalue())['checks_passed'])
            with mock.patch.dict(ns, {'ROOT': Path(t)}):
                with self.assertRaises(FileNotFoundError):
                    ns['snapshots']()
                with mock.patch('sys.stdout', new_callable=__import__('io').StringIO) as out:
                    self.assertEqual(ns['main'](), 1)
                    self.assertEqual(json.loads(out.getvalue())['status'], 'INCOMPLETE_FAIL_CLOSED')
                    self.assertFalse(json.loads(out.getvalue())['checks_passed'])

    def test_real_contaminated_and_missing_symbol_objects(self):
        source = ns['snapshots']()['candidate']
        flags = json.loads(ns['snapshots']()['manifest'])['code_profiles']['queue-consumer-a0-a5']['c']
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        cases = [
            (source.replace(b'unsigned leaf(', b'unsigned missing_leaf('), 'leaf symbol'),
            (source + b'\n__attribute__((used,section(".foreign"))) int foreign = 1;\n', 'section inventory'),
            (source + b'\nextern int foreign(void); __attribute__((used)) int caller(void) { return foreign(); }\n', 'section inventory'),
        ]
        with tempfile.TemporaryDirectory(dir=HERE) as t:
            d = Path(t)
            env.update({'TEMP': t, 'TMP': t, 'TMPDIR': t})
            for index, (mutant, reason) in enumerate(cases):
                self.assertNotEqual(mutant, source)
                path = d / 'leaf.c'
                path.write_bytes(mutant)
                obj = d / ('bad' + str(index) + '.o')
                ns['execute']([ns['CLANG'], *flags, '-Dleaf=' + ns['NAME'], '-nostdinc', '-c', path, '-o', obj], d, env)
                elf = ns['inspect'](obj.read_bytes())
                if index == 2:
                    self.assertTrue(elf['relocations'])
                with self.assertRaisesRegex(ValueError, '^' + reason + '$'):
                    ns['validate'](elf, ns['EXPECTED'])

    def test_source_snapshot_is_checked_after_compiler(self):
        original = ns['execute']
        def tamper(cmd, cwd, env):
            result = original(cmd, cwd, env)
            if '-c' in cmd:
                (Path(cwd) / 'leaf.c').write_bytes(b'polluted')
            return result
        with mock.patch.dict(ns, {'execute': tamper}):
            with self.assertRaisesRegex(ValueError, '^source snapshot changed$'):
                ns['run']()


if __name__ == '__main__':
    unittest.main(verbosity=2)
