import copy
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import survey


class SurveyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins = json.loads((survey.HERE / 'manifest.json').read_bytes())
        cls.data = survey.inventory(survey.ROOT)
        cls.patch = survey.PATCH.read_bytes()

    def test_actual_and_mutations(self):
        self.assertEqual(set(survey.audit(self.data, self.data, self.pins, self.patch)), survey.EXPECTED_MATCHES)
        for change in ('remove', 'add', 'content', 'drift', 'patch', 'pins'):
            a = self.data.copy(); b = self.data.copy(); pins = copy.deepcopy(self.pins); p = self.patch
            name = next(iter(a))
            if change == 'remove': del a[name]; del b[name]
            if change == 'add': a['scripts/new'] = b['scripts/new'] = b'x'
            if change == 'content': a[name] += b'x'; b[name] += b'x'
            if change == 'drift': b[name] += b'x'
            if change == 'patch': p += b'x'
            if change == 'pins': pins['patch_sha256'] = 'bad'
            with self.subTest(change=change), self.assertRaises(ValueError):
                survey.audit(a, b, pins, p)

    def test_manifest_guard(self):
        self.assertEqual(survey.digest((survey.HERE / 'manifest.json').read_bytes()), survey.EXPECTED_MANIFEST)
        with patch.object(survey, 'EXPECTED_MANIFEST', 'bad'), patch.object(sys, 'argv', ['survey']):
            self.assertEqual(survey.main(), 1)

    def test_cli_normal_optimized_and_unsupported(self):
        for opts in ([], ['-O']):
            for extra in ([], ['--unsupported']):
                p = subprocess.run([sys.executable, '-I', '-B', *opts, str(survey.HERE / 'survey.py'), *extra], capture_output=True, text=True)
                self.assertEqual(p.returncode, 1)
                result = json.loads(p.stdout)
                self.assertIs(result['local_inventory'], not extra)
                self.assertIs(result['passed'], False)
                self.assertIs(result['global_passed'], False)
                if extra: self.assertNotIn('references', result)

    def test_main_snapshots_and_fail_closed(self):
        sources = [survey.HERE / 'survey.py', survey.HERE / 'manifest.json', survey.PATCH]
        content = {p: p.read_bytes() for p in sources}
        for scenario in ('success', 'source_error', 'post_source_error', 'source_drift',
                         'patch', 'inventory_error', 'post_inventory_error', 'inventory_drift',
                         'arguments'):
            calls = {p: 0 for p in sources}
            inventories = []

            def read(path):
                calls[path] += 1
                if path == sources[0] and ((scenario == 'source_error' and calls[path] == 1) or
                                           (scenario == 'post_source_error' and calls[path] == 2)):
                    raise OSError('read')
                data = content[path]
                if path == sources[0] and scenario == 'source_drift' and calls[path] == 2:
                    data += b'x'
                if path == sources[2] and scenario == 'patch':
                    data += b'x'
                return data

            def inventory(root):
                inventories.append(root)
                if ((scenario == 'inventory_error' and len(inventories) == 1) or
                    (scenario == 'post_inventory_error' and len(inventories) == 2)):
                    raise OSError('inventory')
                data = self.data.copy()
                if scenario == 'inventory_drift' and len(inventories) == 2:
                    data['scripts/extra'] = b'x'
                return data

            output = io.StringIO()
            args = ['survey', '--bad'] if scenario == 'arguments' else ['survey']
            with self.subTest(scenario=scenario), patch.object(Path, 'read_bytes', read), \
                 patch.object(survey, 'inventory', inventory), patch.object(sys, 'argv', args), \
                 contextlib.redirect_stdout(output):
                self.assertEqual(survey.main(), 1)
                result = json.loads(output.getvalue())
                self.assertEqual(calls, {p: 2 for p in sources})
                self.assertEqual(inventories, [survey.ROOT, survey.ROOT])
                self.assertIs(result['local_inventory'], scenario == 'success')
                self.assertIs(result['passed'], False)
                self.assertIs(result['global_passed'], False)
                if scenario == 'success':
                    self.assertEqual(set(result['references']), survey.EXPECTED_MATCHES)
                    self.assertEqual(result['file_count'], len(self.data))
                else:
                    self.assertEqual(set(result), {'local_inventory', 'passed', 'global_passed'})

    def test_hypothetical_consumer_semantics(self):
        old = {'name': 'example', 'available': True}
        new = dict(old, ready=None, service_online=None, mcp_registered=None, capability_probed=False)
        # Strict-key validator rejects additive properties; permissive validator accepts.
        validate = lambda row: set(row) == {'name', 'available'}
        self.assertTrue(validate(old)); self.assertFalse(validate(new))
        self.assertFalse(bool(new['ready']))  # unknown collapses to false in a truthy check
        self.assertIsNone(new['ready'])
        self.assertFalse(new['capability_probed'])


if __name__ == '__main__':
    unittest.main()
