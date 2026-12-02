import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent

class OfflineProbe(unittest.TestCase):
    def test_normal_and_optimized(self):
        reports = []
        for flags in ([], ['-O']):
            p = subprocess.run([sys.executable, *flags, str(HERE/'probe.py')], capture_output=True, text=True, timeout=240)
            self.assertEqual(p.returncode, 0, p.stderr)
            d = json.loads(p.stdout); reports.append(d)
            self.assertEqual(d['status'], 'INCOMPLETE_NOT_INTEGRATED')
            self.assertTrue(d['bin_identity_mutation_rejected'])
            self.assertEqual(len(d['cases']), 16)
            for lang in ('c', 'cpp'):
                self.assertEqual(d['stdint_witness'][lang]['sha256'], '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34')
            for lang in ('c', 'cpp'):
                self.assertEqual(d['caller'][lang]['jal_target'], '0xc35a')
                for key, c in d['cases'].items():
                    if not key.startswith(lang+'/'): continue
                    self.assertEqual(c['compile']['rc'], 0)
                    self.assertEqual(c['link']['rc'], 0)
                    self.assertTrue(c['address_match'])
                    self.assertTrue(c['symbol_ok'])
                    self.assertFalse(c['true_match'])
                c = d['cases'][lang+'/volatile_scalar']
                self.assertFalse(c['wrong_address']['address_match'])
                controls = d['caller'][lang+'_controls']
                self.assertTrue(controls['positive']['true_match'])
                self.assertFalse(controls['byte_mutation']['true_match'])
                self.assertFalse(controls['byte_mutation']['bytes_match'])
                self.assertTrue(controls['byte_mutation']['symbol_ok'])
                self.assertFalse(controls['symbol_mutation']['true_match'])
                self.assertTrue(controls['symbol_mutation']['bytes_match'])
                self.assertFalse(controls['symbol_mutation']['symbol_ok'])
        for d in reports: d.pop('python_optimize')
        self.assertEqual(reports[0], reports[1])

    def test_tool_failures_do_not_report_matches(self):
        spec = importlib.util.spec_from_file_location('c35a_probe', HERE/'probe.py')
        probe = importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)
        real_run = probe.run
        for fail_kind in ('compile', 'link'):
            def failing(args, cwd):
                is_compile = '-c' in args
                if (fail_kind == 'compile' and is_compile) or (fail_kind == 'link' and not is_compile):
                    return {'rc': 1, 'stdout': '', 'stderr': '<redacted>'}
                return real_run(args, cwd)
            out = io.StringIO()
            with mock.patch.object(probe, 'run', side_effect=failing), mock.patch.object(sys, 'argv', ['probe.py']), contextlib.redirect_stdout(out):
                with self.assertRaisesRegex(probe.ProbeError, fail_kind+' failed'):
                    probe.main()
            self.assertNotIn('matching_cases', out.getvalue())

    def test_caller_and_manifests_synchronously_tampered(self):
        spec = importlib.util.spec_from_file_location('pin_probe', HERE/'probe.py')
        probe = importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for p in probe.PINS:
                path = root/p; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes((probe.ROOT/p).read_bytes())
            caller = root/probe.CALLER
            caller.write_bytes(caller.read_bytes()+b'\n/* mutation */\n')
            digest = probe.sha(caller.read_bytes())
            for name in ('source-manifest.json', 'source-build-manifest.json'):
                obj = json.loads((probe.ROOT/'src'/name).read_text(encoding='utf-8'))
                entry = next(x for x in obj['files'] if x.get('destination') == probe.CALLER)
                entry['sha256'] = digest
                if 'origin_sha256' in entry: entry['origin_sha256'] = digest
                (root/'src'/name).write_text(json.dumps(obj), encoding='utf-8')
            out=io.StringIO()
            with mock.patch.object(probe, 'ROOT', root), mock.patch.object(sys, 'argv', ['probe.py']), contextlib.redirect_stdout(out):
                with self.assertRaisesRegex(probe.ProbeError, 'input identity: .*callback_flow'):
                    probe.main()
            self.assertEqual(out.getvalue(), '')

    def test_include_environment_and_stdint_mismatch(self):
        spec = importlib.util.spec_from_file_location('header_probe', HERE/'probe.py')
        probe = importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)
        config = json.loads((probe.ROOT/probe.SPEC).read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as t:
            d=Path(t); (d/'stdint.h').write_text('#error polluted include path\n',encoding='ascii')
            env=os.environ.copy()
            for name in probe.ENV_REMOVE: env[name]=str(d)
            for opt in ([], ['-O']):
                p=subprocess.run([sys.executable,*opt,str(HERE/'probe.py')],env=env,capture_output=True,text=True,timeout=240)
                self.assertEqual(p.returncode,0,p.stderr)
                result=json.loads(p.stdout)
                for lang in ('c','cpp'):
                    self.assertEqual(result['stdint_witness'][lang]['sha256'], config['stdint_sha256'])
                    self.assertEqual(result['cases'][lang+'/volatile_scalar']['bytes'],'37c50020034525f18280')
            for lang in ('c','cpp'):
                with mock.patch.dict(os.environ, env, clear=True):
                    with self.assertRaisesRegex(probe.ProbeError, 'stdint witness hash mismatch'):
                        probe.verify_stdint(probe.CLANG,config['flags'][lang],'0'*64,d)

    def test_unpinned_tool_and_cli(self):
        spec = importlib.util.spec_from_file_location('c35a_cli_probe', HERE/'probe.py')
        probe = importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)
        p = subprocess.run([sys.executable, str(HERE/'probe.py'), '--clang', str(probe.CLANG), '--ld', str(probe.LD)], capture_output=True, text=True, timeout=240)
        self.assertEqual(p.returncode, 0, p.stderr)
        p = subprocess.run([sys.executable, str(HERE/'probe.py'), '--clang', sys.executable, '--ld', str(probe.LD)], capture_output=True, text=True, timeout=240)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('INCOMPLETE', p.stderr)
        self.assertNotIn('matching_cases', p.stdout)
        self.assertNotIn(sys.executable, p.stderr)

if __name__ == '__main__': unittest.main()
