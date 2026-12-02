import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
import model


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.build, cls.p = model.inputs()
        cls.s, cls.b = model.construct(cls.source, cls.build, cls.p)

    def check(self, s, b):
        model.guard(model.encode(s), model.encode(b), self.source, self.build, self.p)

    def test_positive_and_mutations(self):
        self.check(self.s, self.b)
        i, j = self.p['source_file_index'], self.p['source_unit_index']
        def mutate(which, operation):
            s, b = copy.deepcopy(self.s), copy.deepcopy(self.b)
            operation(s if which == 's' else b)
            with self.assertRaises(ValueError):
                self.check(s, b)
        cases = [
            ('s', lambda x: x['files'].reverse()),
            ('s', lambda x: x['files'].insert(i + 1, copy.deepcopy(x['files'][i + 1]))),
            ('s', lambda x: x['files'].pop(i + 1)),
            ('s', lambda x: x['files'].pop(0)),
            ('s', lambda x: x['native_units'].insert(j + 1, copy.deepcopy(x['native_units'][j + 1]))),
            ('s', lambda x: x.update({'unexpected_alias': 'x'})),
            ('s', lambda x: x.update({'schema': None})),
            ('b', lambda x: x['files'].reverse()),
            ('b', lambda x: x['files'].pop(0)),
            ('b', lambda x: x['native_units'].pop(j + 1)),
            ('b', lambda x: x['code_profiles'].pop(self.p['profile_name'])),
            ('b', lambda x: x.update({'unexpected_alias': 'x'})),
            ('b', lambda x: x['code_profiles'][self.p['profile_name']]['c'].append('-bad')),
        ]
        for n, (which, op) in enumerate(cases):
            with self.subTest(n=n):
                mutate(which, op)

    def test_each_ordinary_record_deletion(self):
        i, j = self.p['source_file_index'], self.p['source_unit_index']
        for which, original in (('s', self.s), ('b', self.b)):
            for key, special in (('files', {i, i + 1}), ('native_units', {j + 1})):
                for n in range(len(original[key])):
                    if n in special:
                        continue
                    s, b = copy.deepcopy(self.s), copy.deepcopy(self.b)
                    del (s if which == 's' else b)[key][n]
                    with self.subTest(which=which, key=key, index=n), self.assertRaises(ValueError):
                        self.check(s, b)

    def test_each_ordinary_record_same_index_mutation(self):
        i, j = self.p['source_file_index'], self.p['source_unit_index']
        for which, original, label in (('s', self.s, 'source'), ('b', self.b, 'build')):
            for key, special, boundary in (('files', {i, i + 1}, i),
                                           ('native_units', {j + 1}, j + 1)):
                sides = set()
                for n, record in enumerate(original[key]):
                    if n in special:
                        continue
                    sides.add('before' if n < boundary else 'after')
                    s, b = copy.deepcopy(self.s), copy.deepcopy(self.b)
                    target = (s if which == 's' else b)[key][n]
                    # Pinned manifests currently have a string scalar in every ordinary record.
                    field = next((k for k, v in record.items() if isinstance(v, str)), None)
                    with self.subTest(which=which, key=key, index=n, field=field):
                        self.assertIsNotNone(field, 'ordinary record lacks a mutable string scalar')
                        target[field] += '__unauthorized_mutation__'
                        with self.assertRaises(ValueError) as caught:
                            self.check(s, b)
                        self.assertEqual(str(caught.exception), label + ' baseline exact comparison')
                self.assertEqual(sides, {'before', 'after'}, (which, key))

    def test_strict_json(self):
        b = model.encode(self.b)
        for bad in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e999}', b'{'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                model.guard(bad, b, self.source, self.build, self.p)

    def test_exit(self):
        script = Path(model.__file__)
        for flags in ([], ['-O']):
            r = subprocess.run([sys.executable, *flags, '-B', str(script)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stderr)
            result = json.loads(r.stdout)
            self.assertIs(result['passed'], False)
            self.assertIs(result['generator_entered'], False)


if __name__ == '__main__':
    unittest.main()
