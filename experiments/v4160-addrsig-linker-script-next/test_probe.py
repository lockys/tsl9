import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('probe', Path(__file__).with_name('probe.py'))
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class Negatives(unittest.TestCase):
    def test_bad_links(self):
        for link in (0, 4):
            self.assertFalse(p.valid_link({'symtab_index': 3, 'addrsig': {'link': link}}))
        self.assertTrue(p.valid_link({'symtab_index': 3, 'addrsig': {'link': 3}}))

    def test_differences_not_ignored(self):
        a = {'sections': [1], 'symbols': [2], 'relocations': [3]}
        for key in a:
            b = dict(a)
            b[key] = []
            self.assertFalse(p.compare(a, b)[key])

    def test_pair_negative_and_cli_verdict(self):
        def obj(link, raw):
            return {'symtab_index': 3, 'addrsig': {'link': link, 'raw': raw},
                    'sections': [], 'symbols': [], 'relocations': []}
        observation = p.observe_pair(obj(3, '05'), obj(0, '06'))
        self.assertFalse(observation['keep_link_valid'])
        self.assertFalse(observation['raw_addrsig_equal'])
        self.assertFalse(observation['identity_verified'])
        self.assertEqual(observation['exact_equal'], {'sections': True, 'symbols': True, 'relocations': True})
        self.assertNotIn('exact_differences', observation)
        synthetic = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False,
                     'observation_complete': True, 'case': observation}
        output = io.StringIO()
        with mock.patch.object(p, 'main', return_value=synthetic), contextlib.redirect_stdout(output):
            self.assertEqual(p.cli(), 1)
        self.assertEqual(json.loads(output.getvalue()), synthetic)

    def test_observation_check_rejects_changed_link(self):
        expected = {'owner': (204, 224, 112), 'split': (203, 222, 111),
                    'leaf': (7, 1, 1), 'split_leaf': (204, 223, 112)}
        cases = {}
        for lang in ('c', 'cpp'):
            cases[lang] = {}
            for name, (index, size, count) in expected.items():
                sig = {'section': 0, 'link': 0, 'raw': '05' if name == 'leaf' else '00' * size,
                       'entries': [0] * count}
                obj = {'symtab_index': index, 'addrsig': sig, 'sections': [{'type': 0x6fff4c03}]}
                cases[lang][name] = {'control': obj, 'keep': obj, 'raw_addrsig_equal': True,
                                     'exact_equal': {'sections': False, 'symbols': False, 'relocations': name == 'leaf'}}
        p.check_observations(cases)
        cases['c']['owner']['keep']['addrsig']['link'] = 1
        with self.assertRaises(p.ProbeError):
            p.check_observations(cases)

    def test_process_exit_for_incomplete_verdict(self):
        code = ("import importlib.util,sys; "
                "s=importlib.util.spec_from_file_location('probe',sys.argv[1]); "
                "p=importlib.util.module_from_spec(s); s.loader.exec_module(p); "
                "p.main=lambda: {'status':'INCOMPLETE_FAIL_CLOSED','passed':False,'observation_complete':True}; "
                "sys.exit(p.cli())")
        proc = subprocess.run([sys.executable, '-B', '-c', code, str(Path(p.__file__))],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(json.loads(proc.stdout)['status'], 'INCOMPLETE_FAIL_CLOSED')

    def test_command_failure_cli_diagnostic(self):
        failure = subprocess.CompletedProcess(['secret'], 7, b'', b'private path')
        def failing_main():
            return p.run_command(['secret'], '.', {}, 'c owner control link')
        output = io.StringIO()
        with mock.patch.object(p.subprocess, 'run', return_value=failure), mock.patch.object(p, 'main', side_effect=failing_main), contextlib.redirect_stdout(output):
            self.assertEqual(p.cli(), 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result['diagnostic'], 'c owner control link: tool returned nonzero')
        self.assertNotIn('private', output.getvalue())
        self.assertFalse(result['observation_complete'])

    def test_uleb_negative(self):
        prior = p.PRIOR.read_bytes()
        self.assertEqual(p.sha(prior), p.PIN)
        n = {'__file__': str(p.PRIOR), '__name__': 'prior'}
        exec(compile(prior, '<prior>', 'exec'), n)
        for blob in (b'\x80', b'\xff\xff\xff\xff\x10'):
            with self.assertRaises(ValueError):
                n['uleb'](blob)


if __name__ == '__main__':
    unittest.main()
