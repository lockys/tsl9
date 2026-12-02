import copy
import json
import os
import runpy
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE / 'map.py'))
ROOT = M['ROOT']
support = runpy.run_path(str(ROOT / 'scripts/source-build-support.py'))
manifest = support['metadata']()
ELF = runpy.run_path(str(support['PARSER']))['ELF']
mapping = json.loads(M['MAP'].read_text(encoding='utf-8'))
build = Path(os.environ['TSL9_FRESH_BUILD'])
def assess(mapping, manifest, elf, **kwargs):
    return M['assess'](mapping, manifest, elf, build=build, **kwargs)

class TestAssessment(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.result = assess(mapping, manifest, ELF)
    def test_partition(self):
        r = self.result
        self.assertEqual(r['sections'], 6266)
        self.assertEqual(r['bytes'] + sum(g[2] for g in r['gaps']), 76800)
        self.assertEqual(r['gaps'], [['0x14056','0x14c8a',3124], ['0x1a69c','0x1a6a0',4]])
        self.assertTrue(r['matches_current_prelink_pin'])
        self.assertTrue(r['matches_current_linked_pin'])
    def test_wrong_section_count_rejected(self):
        m=copy.deepcopy(mapping); m['expected_sections'] += 1
        with self.assertRaisesRegex(ValueError, 'section count'): assess(m,manifest,ELF)
    def test_wrong_reference_rejected(self):
        with self.assertRaisesRegex(ValueError, 'reference hash'): assess(mapping,manifest,ELF,reference=M['MAP'])
    def test_duplicate_owner_rejected(self):
        m=copy.deepcopy(manifest)
        owner = self.result['records'][0]['owner']
        unit = next(u for u in m['native_units'] + m['native_data_units'] + [m['window'],m['opaque']] if u['curated_unit'] == owner)
        m['native_units'].append(unit)
        with self.assertRaisesRegex(ValueError, 'ambiguous owner'): assess(mapping,m,ELF)
    def test_aggregate_byte_mutation_rejected(self):
        target = self.result['records'][0]['section']
        class MutatedELF:
            def __init__(self, path):
                self.inner = ELF(path)
                self.sections = self.inner.sections
                self.byname = self.inner.byname
                self.mutate = Path(path).name == 'NOT-FLASHABLE-candidate-aliases-c.o'
            def data(self, section):
                data = self.inner.data(section)
                if self.mutate and section['name'] == target:
                    return bytes([data[0] ^ 1]) + data[1:]
                return data
        with self.assertRaisesRegex(ValueError, 'object mismatch'): assess(mapping,manifest,MutatedELF)
    def test_wrong_prelink_pin_rejected(self):
        m = copy.deepcopy(mapping); m['selected_prelink_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'prelink digest'): assess(m, manifest, ELF)
    def test_wrong_linked_pin_rejected(self):
        m = copy.deepcopy(mapping); m['selected_linked_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'linked digest'): assess(m, manifest, ELF)
    def test_excluded_section_rejected(self):
        m=copy.deepcopy(mapping); m['exclude_sections'].append(self.result['records'][0]['section'])
        with self.assertRaisesRegex(ValueError, 'section count'): assess(m,manifest,ELF)

if __name__ == '__main__': unittest.main()
