import copy
import json
import unittest
import check

class PolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = check.snapshot()
        check.pins(cls.data)

    def changed(self, path, fn):
        d = dict(self.data)
        value = json.loads(d[path]); fn(value)
        d[path] = json.dumps(value).encode()
        return d

    def rejects(self, data, message):
        with self.assertRaisesRegex(ValueError, '^' + message + '$'):
            check.analyze(data)

    def test_baseline(self):
        self.assertFalse(check.run()['passed'])
        self.assertTrue(check.run()['local_checks_passed'])

    def test_split_membership_and_policy_location(self):
        policy = check.analyze(self.data)['ordinary_comparison']
        model = policy['synthetic_membership']
        self.assertIn(check.TARGET, model['origin'])
        self.assertNotIn(check.TARGET, model['curated_remainder'])
        self.assertEqual(model['curated_leaf'], [check.TARGET])
        self.assertTrue(check.membership_guard(model['origin'], model['origin']))
        self.assertFalse(model['remainder_passes'])
        self.assertFalse(model['leaf_passes'])
        lines = self.data[policy['script']].decode().splitlines()
        self.assertIn('need(pair[0] == pair[1]', lines[policy['comparison_line'] - 1])

    def test_duplicate_unit(self):
        d = self.changed('src/source-manifest.json', lambda m: m['native_units'].append(copy.deepcopy(next(x for x in m['native_units'] if x['curated_unit'] == check.SOURCE))))
        # Keep inventory count unchanged so uniqueness is the tested guard.
        m = json.loads(d['src/source-manifest.json']); m['native_units'].pop(0); d['src/source-manifest.json'] = json.dumps(m).encode()
        self.rejects(d, 'duplicate unit name')

    def test_source_hash(self):
        d = self.changed('src/source-manifest.json', lambda m: next(x for x in m['files'] if x['destination'] == check.SOURCE).__setitem__('sha256', '0'*64))
        self.rejects(d, 'source record mismatch')

    def test_candidate_hash(self):
        d = dict(self.data); d[check.CANDIDATE] += b'\n'
        self.rejects(d, 'candidate source hash')

    def test_target_alias(self):
        d = dict(self.data); alias = b'\n#define alias ' + check.TARGET.encode() + b'\n'
        d[check.SOURCE] += alias; d[check.ORIGIN] += alias
        with self.assertRaisesRegex(ValueError, '^target alias$'):
            check.reject_alias(d[check.SOURCE])
        self.rejects(d, 'source record mismatch')

if __name__ == '__main__': unittest.main()
