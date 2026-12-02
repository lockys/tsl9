#!/usr/bin/env python3
"""Synthetic model only; never invokes the real generator."""
import copy
import json
import unittest
import validate as v


def raw(x):
    return json.dumps(x, ensure_ascii=True).encode()


def model():
    s = v.parse((v.ROOT / 'src/source-manifest.json').read_bytes())
    b = v.parse((v.ROOT / 'src/source-build-manifest.json').read_bytes())
    p = v.parse((v.HERE / 'proposal.json').read_bytes())
    s['files'][95] = copy.deepcopy(p['derived_record'])
    s['files'].insert(96, copy.deepcopy(p['leaf_record']))
    s['native_units'].insert(69, copy.deepcopy(p['leaf_unit']))
    b['files'][95]['sha256'] = p['derived_record']['sha256']
    b['files'].insert(96, {'destination': p['leaf_record']['destination'], 'sha256': p['leaf_record']['sha256']})
    u = p['leaf_unit']
    b['native_units'].insert(69, {'name': u['name'], 'curated_unit': u['curated_unit'], 'profile': u['profile']})
    b['code_profiles'][p['profile_name']] = copy.deepcopy(p['profile'])
    return s, b


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.s, self.b = model()

    def reject(self, message):
        with self.assertRaises(ValueError) as error:
            v.validate(raw(self.s), raw(self.b))
        self.assertEqual(str(error.exception), message)

    def test_model(self):
        v.validate(raw(self.s), raw(self.b))

    def test_ordinary_record(self):
        self.s['files'][0]['sha256'] = '0' * 64
        self.reject('source candidate differs')

    def test_duplicate_old_key(self):
        s = raw(self.s).replace(b'{', b'{"schema":"evil",', 1)
        with self.assertRaises(ValueError) as error:
            v.validate(s, raw(self.b))
        self.assertEqual(str(error.exception), 'duplicate key: schema')

    def test_duplicate_new_key(self):
        s = raw(self.s).replace(b'"derived_provenance": {', b'"derived_provenance": {"new":"bad",', 1)
        with self.assertRaises(ValueError) as error:
            v.validate(s, raw(self.b))
        self.assertEqual(str(error.exception), 'duplicate key: new')

    def test_multiple_leaf(self):
        self.s['native_units'].append(copy.deepcopy(self.s['native_units'][69]))
        self.reject('source candidate differs')

    def test_profile_missing(self):
        del self.b['code_profiles']['a968-pic-only']
        self.reject('build candidate differs')

    def test_flag(self):
        self.b['code_profiles']['a968-pic-only']['cpp'].remove('-fpic')
        self.reject('build candidate differs')

    def test_flag_order(self):
        self.b['code_profiles']['a968-pic-only']['c'].reverse()
        self.reject('build candidate differs')

    def test_global(self):
        self.b['window']['name'] = 'changed'
        self.reject('build candidate differs')

    def test_metadata_extra(self):
        self.s['native_units'][69]['extra'] = True
        self.reject('source candidate differs')

    def test_type(self):
        self.s['target_execution'] = 0
        self.reject('source candidate differs')

    def test_foreign_field(self):
        self.s['files'][96]['derived_provenance'] = {}
        self.reject('source candidate differs')

    def test_original_preserved(self):
        self.s['files'][95]['derived_provenance']['original_record']['sha256'] = '0'*64
        self.reject('source candidate differs')

    def test_nonfinite(self):
        with self.assertRaises(ValueError) as error:
            v.validate(b'{"x":NaN}', raw(self.b))
        self.assertEqual(str(error.exception), 'non-finite number: NaN')


if __name__ == '__main__':
    unittest.main()
