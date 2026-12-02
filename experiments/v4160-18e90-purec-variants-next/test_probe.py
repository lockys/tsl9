"""Offline regression checks against historical reviewer receipts; never run target code."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path, PureWindowsPath
import subprocess
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
TOOL_DIR = PureWindowsPath(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
MANIFEST_SHA = '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
spec = importlib.util.spec_from_file_location('probe', HERE / 'probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class ProbeChecks(unittest.TestCase):
    def pinned_inputs(self):
        manifest_bytes = probe.MANIFEST.read_bytes()
        image = probe.BIN.read_bytes()
        self.assertEqual(hashlib.sha256(manifest_bytes).hexdigest(), MANIFEST_SHA)
        self.assertEqual(hashlib.sha256(image).hexdigest(), BIN_SHA)
        manifest = json.loads(manifest_bytes)
        unit = next(u for u in manifest['native_units'] if u['name'] == 'ota-runtime')
        self.assertEqual(unit['profile'], 'queue-consumer-a0-a5')
        self.assertEqual(unit['curated_unit'], 'src/native/receive/ota_runtime.c')
        return manifest['code_profiles']['queue-consumer-a0-a5'], image

    def recorded_output(self, summary, name):
        # The receipt records absolute Windows argv, not cwd. build() used the
        # input's parent as cwd, so infer the historical output from c-0.
        rows = summary['results']
        baseline = next(r for r in rows if r['label'] == 'c-0')
        argv = baseline['commands'][0]['argv']
        self.assertEqual(argv[-4], '-c')
        source = PureWindowsPath(argv[-3])
        self.assertTrue(source.is_absolute())
        self.assertEqual(source.name, 'input.c')
        self.assertEqual(source.parent.name, 'c-0')
        out = source.parent.parent
        self.assertEqual(out.name, name)
        flags, _ = self.pinned_inputs()
        self.assertEqual(summary['profile'], flags)
        compiler, linker = str(TOOL_DIR / 'clang.exe'), str(TOOL_DIR / 'ld.lld.exe')
        self.assertEqual(summary['versions'][0]['argv'], [compiler, '--version'])
        self.assertEqual(summary['versions'][1]['argv'], [linker, '--version'])
        for row in rows:
            case_dir = out / row['label']
            input_name = 'wrapper.cpp' if row['lang'] == 'cpp' and row['case'] is None else 'input.c'
            expected = ([compiler] + flags[row['lang']] +
                        ([] if row['case'] is None else ['-DCASE=' + str(row['case'])]) +
                        ['-c', str(case_dir / input_name), '-o', str(case_dir / 'code.o')])
            self.assertEqual(row['commands'][0]['argv'], expected, row['label'])
            if row['status'] == 'linked':
                self.assertEqual(row['commands'][1]['argv'],
                                 [linker, '-m', 'elf32lriscv', '--no-relax', '-Ttext=0x18e90',
                                  '-e', 'candidate_18e90_direct', str(case_dir / 'code.o'),
                                  '-o', str(case_dir / 'code.elf')], row['label'])
        return out

    def validate_artifacts(self, summary, name):
        recorded_out = self.recorded_output(summary, name)
        _, image = self.pinned_inputs()
        self.assertEqual(summary['reference'], probe.bincheck(image).hex())
        self.assertEqual(probe.validate_results(summary['results'], recorded_out),
                         {'linked': 48, 'compile failed': 10})
        for row in summary['results']:
            if row['status'] != 'linked':
                continue
            # Map paths from the validated historical argv into the checked-in
            # receipt directory, not into whatever the old absolute path names now.
            ld = row['commands'][1]['argv']
            obj_path = HERE / name / Path(*PureWindowsPath(ld[-3]).relative_to(recorded_out).parts)
            elf_path = HERE / name / Path(*PureWindowsPath(ld[-1]).relative_to(recorded_out).parts)
            obj, exe = obj_path.read_bytes(), elf_path.read_bytes()
            self.assertEqual(hashlib.sha256(obj).hexdigest(), row['object_sha256'], row['label'])
            self.assertEqual(hashlib.sha256(exe).hexdigest(), row['elf_sha256'], row['label'])
            actual = probe.accept(obj, exe, image)
            for key, value in actual.items():
                self.assertEqual(row[key], value, (row['label'], key))

    def compare_outputs(self, normal, optimized):
        a = {r['label']: r for r in normal['results']}
        b = {r['label']: r for r in optimized['results']}
        self.assertEqual(set(a), set(b))
        out_a = self.recorded_output(normal, 'reviewer-p2-normal')
        out_b = self.recorded_output(optimized, 'reviewer-p2-optimized')
        for label in a:
            x, y = a[label], b[label]
            for key in ('lang', 'case', 'status', 'source_sha256'):
                self.assertEqual(x[key], y[key], (label, key))
            if x['status'] == 'linked':
                for key in ('object_sha256', 'elf_sha256', 'bytes', 'first_8',
                            'size', 'match', 'first_8_match'):
                    self.assertEqual(x[key], y[key], (label, key))
            else:
                for key in ('returncode', 'stdout', 'stderr'):
                    left, right = x['commands'][0][key], y['commands'][0][key]
                    if key == 'stderr':
                        left = left.replace(str(out_a / label), '<case>')
                        right = right.replace(str(out_b / label), '<case>')
                    self.assertEqual(left, right, (label, key))

    def test_receipt_artifacts_and_cross_mode(self):
        names = ('reviewer-p2-normal', 'reviewer-p2-optimized')
        summaries = [json.loads((HERE / name / 'summary.json').read_text(encoding='utf-8')) for name in names]
        for summary, name in zip(summaries, names):
            self.validate_artifacts(summary, name)
        self.compare_outputs(*summaries)
        for index, key, value in ((1, 'bytes', '00'), (1, 'object_sha256', '0' * 64),
                                  (1, 'elf_sha256', '0' * 64), (1, 'match', True),
                                  (4, 'stderr', 'different diagnostic')):
            bad = copy.deepcopy(summaries[1])
            if key == 'stderr':
                bad['results'][index]['commands'][0][key] = value
            else:
                bad['results'][index][key] = value
            with self.subTest(cross_mode=key), self.assertRaises(AssertionError):
                self.compare_outputs(summaries[0], bad)

    def test_coordinated_receipt_mutations_rejected(self):
        name = 'reviewer-p2-normal'
        summary = json.loads((HERE / name / 'summary.json').read_text(encoding='utf-8'))
        bad = copy.deepcopy(summary)
        bad['profile']['c'][0] = '--changed-flag'
        for row in bad['results']:
            if row['lang'] == 'c':
                row['commands'][0]['argv'][1] = '--changed-flag'
        with self.assertRaises(AssertionError):
            self.recorded_output(bad, name)
        for index, value in ((0, r'C:\fake\ld.lld.exe'), (3, '--relax'),
                             (4, '-Ttext=0x18e94'), (6, 'fake_symbol'),
                             (7, r'C:\fake\code.o'), (9, r'C:\fake\code.elf')):
            bad = copy.deepcopy(summary)
            bad['results'][0]['commands'][1]['argv'][index] = value
            if index == 0:
                bad['versions'][1]['argv'][0] = value
            with self.subTest(link_arg=index), self.assertRaises(AssertionError):
                self.recorded_output(bad, name)
        for key in ('bytes', 'first_8', 'size', 'match', 'first_8_match', 'object_sha256', 'elf_sha256'):
            bad = copy.deepcopy(summary)
            row = bad['results'][0]
            row[key] = {'bytes': probe.WINDOW.hex(), 'first_8': probe.WINDOW.hex(),
                        'size': 99, 'match': True, 'first_8_match': True,
                        'object_sha256': '0' * 64, 'elf_sha256': '0' * 64}[key]
            with self.subTest(forged=key), self.assertRaises(AssertionError):
                self.validate_artifacts(bad, name)
        # Coordinated claims of a match cannot substitute for re-reading bytes.
        bad = copy.deepcopy(summary)
        bad['results'][0].update(bytes=probe.WINDOW.hex(), first_8=probe.WINDOW.hex(),
                                 match=True, first_8_match=True)
        with self.assertRaises(AssertionError):
            self.validate_artifacts(bad, name)

    def test_matrix_and_rejections(self):
        for name in ('reviewer-p2-normal', 'reviewer-p2-optimized'):
            out = HERE / name
            summary = json.loads((out / 'summary.json').read_text(encoding='utf-8'))
            rows = summary['results']
            recorded_out = self.recorded_output(summary, name)
            self.assertEqual(probe.validate_results(rows, recorded_out), {'linked': 48, 'compile failed': 10})
            # A blank or different directory must not validate the diagnostics.
            for wrong_out in (PureWindowsPath(''), recorded_out.parent / 'changed'):
                with self.subTest(output=name, wrong_out=str(wrong_out)):
                    with self.assertRaisesRegex(ValueError, 'c-4 unexpected compiler failure'):
                        probe.validate_results(rows, wrong_out)
            # validate_results checks stderr but not argv: check recorded argv too.
            for row_index, row in enumerate(rows):
                if row['status'] != 'compile failed':
                    continue
                input_path = str(recorded_out / row['label'] / 'input.c')
                for replacement in ('', str(recorded_out / 'changed' / 'input.c')):
                    bad = copy.deepcopy(rows)
                    bad[row_index]['commands'][0]['stderr'] = row['commands'][0]['stderr'].replace(input_path, replacement)
                    with self.subTest(output=name, label=row['label'], diagnostic_path=replacement):
                        with self.assertRaisesRegex(ValueError, row['label'] + ' unexpected compiler failure'):
                            probe.validate_results(bad, recorded_out)
                for index in (-3, -1):
                    for replacement in ('', str(recorded_out / 'changed' / ('input.c' if index == -3 else 'code.o'))):
                        bad_summary = copy.deepcopy(summary)
                        bad_summary['results'][row_index]['commands'][0]['argv'][index] = replacement
                        with self.subTest(output=name, label=row['label'], argv_index=index, replacement=replacement):
                            with self.assertRaises(AssertionError):
                                self.recorded_output(bad_summary, name)
                bad_summary = copy.deepcopy(summary)
                bad_summary['results'][row_index]['commands'][0]['argv'][1] = '--changed-flag'
                with self.subTest(output=name, label=row['label'], mutation='compile flag'):
                    with self.assertRaises(AssertionError):
                        self.recorded_output(bad_summary, name)
            for kind in ('wrong_case', 'wrong_diagnostic', 'unexpected_failure', 'missing_case'):
                bad = copy.deepcopy(rows)
                if kind == 'wrong_case':
                    bad[4]['label'] = 'c-5'
                    bad[4]['case'] = 5
                elif kind == 'wrong_diagnostic':
                    bad[4]['commands'][0]['stderr'] = 'fatal error: missing headers'
                elif kind == 'unexpected_failure':
                    bad[1]['status'] = 'compile failed'
                else:
                    bad.pop()
                with self.subTest(output=name, mutation=kind), self.assertRaises(ValueError):
                    probe.validate_results(bad, recorded_out)

    def test_baseline_uses_production_comparator(self):
        image = probe.BIN.read_bytes()
        for name in ('reviewer-p2-normal', 'reviewer-p2-optimized'):
            out = HERE / name
            obj = (out / 'c-0' / 'code.o').read_bytes()
            exe = (out / 'c-0' / 'code.elf').read_bytes()
            ref = probe.text(obj, 1, probe.ADDR)[0]
            probe.require_matching_control(obj, exe, image, ref)
            with patch.object(probe, 'byte_match', return_value=False):
                with self.assertRaisesRegex(ValueError, '^matching control failed$'):
                    probe.require_matching_control(obj, exe, image, ref)
            with self.assertRaisesRegex(ValueError, '^matching control failed$'):
                probe.require_matching_control((out / 'control-mutated.o').read_bytes(),
                                               (out / 'control-mutated.elf').read_bytes(), image, ref)

    def test_missing_tool_and_link_failure_propagate(self):
        with patch.object(probe.subprocess, 'run', side_effect=FileNotFoundError('missing tool')):
            with self.assertRaises(FileNotFoundError):
                probe.run(['missing-tool'], HERE, require_success=False)
        failure = subprocess.CompletedProcess(['ld'], 1, stdout=b'', stderr=b'link failed')
        with patch.object(probe.subprocess, 'run', return_value=failure):
            with self.assertRaisesRegex(ValueError, 'command failed'):
                probe.run(['ld'], HERE)


if __name__ == '__main__':
    unittest.main()
