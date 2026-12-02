import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('derived', Path(__file__).with_name('derived-aggregate.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class MutationTests(unittest.TestCase):
    def test_code_inventory_mutation_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            obj = base / 'unit.o'
            obj.write_bytes(b'object')
            hashes = {'unit.o': hashlib.sha256(b'object').hexdigest()}
            m.artifacts(base, hashes)
            obj.write_bytes(b'mutant')
            with self.assertRaises(ValueError):
                m.artifacts(base, hashes)
            obj.unlink()
            with self.assertRaises(ValueError):
                m.artifacts(base, hashes)

    def test_verifier_replacement_and_empty_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / 'verifier.py'
            script.write_text('print("{}")')
            with patch.object(m, 'VERIFIERS', {'verifier.py': m.digest(script)}), patch.object(m, 'IMPORT_PINS', {}):
                m.check_verifiers(root)
                script.write_text('pass')
                with self.assertRaises(ValueError):
                    m.check_verifiers(root)
            with self.assertRaises(ValueError):
                m.run([sys.executable, '-c', 'pass'], root)

    def test_real_import_mutation_and_missing(self):
        root = Path(os.environ.get('TEMP', '')) / 'tsl9-residual-isolated-jmcwxtm0'
        if not (root / 'src/source-manifest.json').is_file():
            self.skipTest('recorded isolated tree unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)
            for rel in (*m.VERIFIERS, *m.IMPORT_PINS):
                target = copy / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(root / rel, target)
            m.check_verifiers(copy)
            target = copy / 'experiments/tsl9-feature-dispatch-tree/elf_reader-v5.py'
            original = target.read_bytes()
            target.write_bytes(original + b'\n# mutation\n')
            with self.assertRaises(ValueError):
                m.check_verifiers(copy)
            target.unlink()
            with self.assertRaises(FileNotFoundError):
                m.check_verifiers(copy)

    def test_recorded_artifact_mix(self):
        root = Path(os.environ.get('TEMP', '')) / 'tsl9-residual-isolated-jmcwxtm0'
        if not (root / 'src/source-manifest.json').is_file():
            self.skipTest('recorded isolated tree unavailable')
        summary = json.loads((m.HERE / 'receipt.json').read_bytes())
        manifest = json.loads((root / 'src/source-manifest.json').read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            copies = []
            for unit, row in zip(manifest['native_data_units'][:2], summary['rows'][:2]):
                base = (root / unit['formal_receipts'][0]).parent.parent / m.TAG
                copy = Path(tmp) / unit['name']
                shutil.copytree(base, copy)
                m.check_receipt(copy / 'measurement.json', row['receipt_sha256'])
                record = json.loads((copy / 'measurement.json').read_bytes())
                m.data_artifacts(copy, record)
                copies.append((copy, record))
            target = copies[0][0] / 'c/origin/unit.o'
            shutil.copyfile(copies[1][0] / 'c/origin/unit.o', target)
            with self.assertRaises(ValueError):
                m.data_artifacts(*copies[0])
            with self.assertRaises(ValueError):
                m.check_receipt(copies[1][0] / 'measurement.json', summary['rows'][0]['receipt_sha256'])

    def test_data_objects_receipts_and_mixed_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            record = {'modes': {}}
            for mode in ('c', 'cpp'):
                record['modes'][mode] = {}
                for variant in ('origin', 'curated'):
                    folder = base / mode / variant
                    folder.mkdir(parents=True)
                    entries = {}
                    for name in ('unit.o', 'unit.d', 'read.log', 'compile.log'):
                        content = (mode + variant + name).encode()
                        (folder / name).write_bytes(content)
                        entries[name] = {'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
                    record['modes'][mode][variant] = {'artifacts': entries}
            m.data_artifacts(base, record)
            obj = base / 'c/origin/unit.o'
            obj.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                m.data_artifacts(base, record)
            obj.unlink()
            with self.assertRaises(ValueError):
                m.data_artifacts(base, record)
            receipt = base / 'measurement.json'
            receipt.write_text(json.dumps(record))
            pin = m.digest(receipt)
            m.check_receipt(receipt, pin)
            receipt.write_text('{}')
            with self.assertRaises(ValueError):
                m.check_receipt(receipt, pin)
            receipt.unlink()
            with self.assertRaises(FileNotFoundError):
                m.check_receipt(receipt, pin)
            summary = {'complete': True, 'tag': m.TAG, 'manifest_sha256': m.MANIFEST_SHA}
            m.check_run(summary)
            summary['tag'] = 'another-run'
            with self.assertRaises(ValueError):
                m.check_run(summary)


if __name__ == '__main__':
    unittest.main()
