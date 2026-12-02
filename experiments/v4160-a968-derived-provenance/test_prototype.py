import copy
import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest

P = runpy.run_path(str(Path(__file__).with_name('prototype.py')))

class NegativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.fresh_run = Path(cls.temp.name)/'fresh-run'
        P['create'](cls.fresh_run)
        P['audit'](cls.fresh_run)

    def test_replacement_rejects_missing_error_and_duplicate(self):
        data = (P['ROOT']/P['ORIGIN']).read_bytes()
        for bad in (data.replace(P['START'], b''), data.replace(P['BEFORE'], P['BEFORE'].replace(b'1385u', b'1386u')), data + P['START'], data + P['END']):
            with self.assertRaises(ValueError): P['derive'](bad)

    def test_other_function_and_alloc_relocation_changes_rejected(self):
        receipt = json.loads((self.fresh_run/'receipt.json').read_bytes())
        for mode in ('c', 'cpp'):
            facts = receipt['modes'][mode]['facts']
            for field in ('functions', 'allocated_sections', 'relocations'):
                changed = copy.deepcopy(facts['derived'])
                if field == 'functions': changed[field][0]['code_sha256'] = 'bad'
                elif field == 'allocated_sections': changed[field][0]['sha256'] = 'bad'
                else: changed[field][0]['offset'] += 1
                with self.assertRaises(ValueError): P['compare'](facts['original'], changed)

    def test_modified_derived_and_reuse_rejected(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            out = Path(d)/'copy'
            shutil.copytree(self.fresh_run, out)
            with (out/'derived/origin.c').open('ab') as f: f.write(b'/* altered */')
            with self.assertRaises(ValueError): P['audit'](out)
            with self.assertRaises(FileExistsError): P['create'](out)

    def test_missing_object_rejected(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            out = Path(d)/'copy'
            shutil.copytree(self.fresh_run, out)
            (out/'c-derived.o').unlink()
            with self.assertRaisesRegex(ValueError, 'missing object: c-derived\\.o'):
                P['audit'](out)

if __name__ == '__main__': unittest.main()
