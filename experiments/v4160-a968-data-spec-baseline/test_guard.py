#!/usr/bin/env python3
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('guard', Path(__file__).with_name('guard.py'))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


class GuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.fixed, cls.data = g.load_inputs()
        cls.path = next(iter(cls.data))
        cls.raw = cls.data[cls.path][0]
        cls.pin = g.sha(cls.raw)

    def rejected(self, expected, fn, *args):
        with self.assertRaises(ValueError) as e:
            fn(*args)
        self.assertEqual(str(e.exception), expected)

    def mutate(self, raw, old, new):
        self.assertEqual(raw.count(old), 1)
        changed = raw.replace(old, new, 1)
        self.assertNotEqual(raw, changed)
        return changed

    def test_specs_and_comparison(self):
        g.check_spec(self.raw, self.path, self.pin)
        g.compare_data(self.manifest, self.fixed, self.data)

    def test_duplicate_nested_key(self):
        raw = self.mutate(self.raw, b'"flags": {', b'"flags": {"c": [],')
        self.rejected('duplicate JSON key: c', g.check_spec, raw, self.path, self.pin)

    def test_nonfinite(self):
        for value in (b'NaN', b'Infinity', b'-Infinity', b'1e999', b'-1e999'):
            with self.subTest(value=value):
                raw = self.mutate(self.raw, b'"profile": "ring-bank"', b'"profile": [ {"n": ' + value + b'} ]')
                self.rejected('non-finite JSON number: ' + value.decode(), g.check_spec, raw, self.path, self.pin)

    def test_spec_field_value_type_order_and_missing(self):
        variants = [
            (b'"profile": "ring-bank"', b'"profile": "other"'),
            (b'"profile": "ring-bank"', b'"profile": true'),
            (b'  "profile": "ring-bank",\n', b''),
            (b'  "profile": "ring-bank",\n  "flags":', b'  "flags_extra": 1,\n  "profile": "ring-bank",\n  "flags":'),
            (b'  "schema": "TSL9-original-vector-data-native-v1",\n  "firmware": "firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin",', b'  "firmware": "firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin",\n  "schema": "TSL9-original-vector-data-native-v1",'),
        ]
        for old, new in variants:
            with self.subTest(old=old):
                raw = self.mutate(self.raw, old, new)
                self.rejected('pin mismatch: ' + self.path, g.check_spec, raw, self.path, self.pin)

    def test_flags_shape_even_with_test_pin(self):
        raw = self.mutate(self.raw, b'"--target=riscv32-unknown-elf",', b'true,') if self.raw.count(b'"--target=riscv32-unknown-elf",') == 1 else self.mutate(self.raw, b'"c": [\n      "--target=riscv32-unknown-elf",', b'"c": [\n      true,')
        self.rejected('spec flags type: ' + self.path + ':c', g.check_spec, raw, self.path, g.sha(raw))
        raw = self.mutate(self.raw, b'"flags": {', b'"flags": {"other": [],')
        self.rejected('spec flags modes: ' + self.path, g.check_spec, raw, self.path, g.sha(raw))

    def test_pinned_sources(self):
        for path, pin in g.PINS.items():
            raw = (g.ROOT / path).read_bytes()
            g.pinned(raw, pin, path)
            changed = raw + b' '
            self.assertNotEqual(raw, changed)
            self.rejected('pin mismatch: ' + path, g.pinned, changed, pin, path)

    def test_fixed_data_components(self):
        for key, message in [('native_data_units', 'fixed data units/order'), ('data_profiles', 'fixed data profiles/flags'), ('window', 'fixed window'), ('opaque', 'fixed opaque')]:
            with self.subTest(key=key):
                x = copy.deepcopy(self.fixed)
                if key == 'native_data_units': x[key].reverse()
                elif key == 'data_profiles': x[key].clear()
                else: x[key]['profile'] = 'changed'
                self.rejected(message, g.compare_data, self.manifest, x, self.data)

    def test_generated_whole_file(self):
        raw = (g.ROOT / 'src/source-build-manifest.json').read_bytes()
        g.compare_generated(raw, raw)
        changed = self.mutate(raw, b'"code_profiles": {', b'"extra": 1,\n  "code_profiles": {')
        self.rejected('generated manifest differs from fixed manifest', g.compare_generated, changed, raw)
        changed = self.mutate(raw, b'"code_profiles": {', b'"code_profiles": {},\n  "code_profiles": {')
        self.rejected('duplicate JSON key: code_profiles', g.compare_generated, changed, raw)

    def test_full_run_isolated(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'input'
            for path in list(g.PINS) + list(self.data):
                dest = root / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(g.ROOT / path, dest)
            reference = Path(temp) / 'reference'
            shutil.copytree(g.REFERENCE, reference, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            g.run(root, reference)
            path = root / self.path
            raw = path.read_bytes()
            path.write_bytes(self.mutate(raw, b'"profile": "ring-bank"', b'"profile": "other"'))
            self.rejected('pin mismatch: ' + self.path, g.run, root, reference)
            path.write_bytes(raw)
            path = root / 'src/source-manifest.json'
            raw = path.read_bytes()
            path.write_bytes(self.mutate(raw, b'"schema": "TSL9-curated-source-v1"', b'"schema": "changed"'))
            self.rejected('pin mismatch: src/source-manifest.json', g.run, root, reference)
            path.write_bytes(raw)
            def change_output(output):
                return self.mutate(output, b'"code_profiles": {', b'"extra": 1,\n  "code_profiles": {')
            self.rejected('generated manifest differs from fixed manifest', g.run, root, reference, change_output)


if __name__ == '__main__':
    unittest.main()
