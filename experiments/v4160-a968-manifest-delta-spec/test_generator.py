#!/usr/bin/env python3
"""Run the pinned formal generator in disposable, isolated copies; no target execution."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import validate as v


def guard():
    path = v.ROOT / 'experiments/v4160-a968-data-spec-baseline/guard.py'
    v.need(v.sha(path.read_bytes()) == v.GUARD_PIN, 'baseline guard pin')
    spec = importlib.util.spec_from_file_location('baseline_guard', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class GeneratorTests(unittest.TestCase):
    def test_proposal_against_formal_generator(self):
        g = guard()
        source, build = v.expected()
        _, _, data = g.load_inputs()
        g.compare_data(*g.load_inputs())
        proposal = v.parse((v.HERE / 'proposal.json').read_bytes())
        with tempfile.TemporaryDirectory(prefix='a968-delta-') as temp:
            temp = Path(temp)
            tree = temp / 'tree'
            for name in ('src', 'scripts', 'experiments', 'analysis'):
                root = g.REFERENCE / name
                for path in root.rglob('*'):
                    self.assertFalse(path.is_symlink(), str(path))
                shutil.copytree(root, tree / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            for path in ('scripts/generate-source-build-manifest.py', 'scripts/verify-curated-source.py', 'src/source-manifest.json'):
                g.pinned((tree / path).read_bytes(), g.PINS[path], 'snapshot ' + path)
            for path, (content, _) in data.items():
                dest = tree / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
            out = temp / 'candidate.json'
            cmd = [sys.executable] + (['-O'] if not __debug__ else []) + ['-B', str(tree / 'scripts/generate-source-build-manifest.py'), '--out', str(out)]
            baseline = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
            self.assertEqual(baseline.returncode, 0, baseline.stderr)
            self.assertEqual(out.read_bytes(), (v.ROOT / 'src/source-build-manifest.json').read_bytes())
            out.unlink()
            derived = v.ROOT / 'experiments/v4160-a968-derived-schema/derived-origin.c'
            leaf = v.ROOT / proposal['leaf_record']['origin']
            for origin, dest in ((derived, tree / proposal['derived_record']['destination']),
                                 (leaf, tree / proposal['leaf_record']['destination']),
                                 (leaf, tree / proposal['leaf_record']['origin'])):
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(origin, dest)
            (tree / 'src/source-manifest.json').write_text(json.dumps(source), encoding='utf-8')
            v.validate(json.dumps(source).encode(), json.dumps(build).encode())
            result = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(result.stderr.strip().splitlines()[-1], 'ValueError: Exact recorded adaptations: src/native/receive/state_leaf_reads.c')
            self.assertFalse(out.exists())
            # Diagnostic counterfactual only: point at derived origin rather than the
            # proposal's original origin. This is not proposal conformance.
            alternate = copy.deepcopy(source)
            record = alternate['files'][proposal['source_file_index']]
            record['origin'] = 'experiments/diagnostic-derived.c'
            record['origin_sha256'] = record['sha256']
            shutil.copyfile(derived, tree / record['origin'])
            (tree / 'src/source-manifest.json').write_text(json.dumps(alternate), encoding='utf-8')
            result = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(result.stderr.strip().splitlines()[-1], 'ValueError: Unexpected source inventory')
            self.assertFalse(out.exists())
            duplicate = copy.deepcopy(alternate)
            duplicate['files'].append(copy.deepcopy(duplicate['files'][proposal['source_file_index'] + 1]))
            (tree / 'src/source-manifest.json').write_text(json.dumps(duplicate), encoding='utf-8')
            result = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(result.stderr.strip().splitlines()[-1], 'ValueError: Unique destination paths')
            self.assertFalse(out.exists())
            # The unchanged formal flags function does not implement the new PIC profile.
            code = ("import json,runpy; m=runpy.run_path('scripts/verify-curated-source.py'); "
                    "u=" + repr(proposal['leaf_unit']) + "; "
                    "print(json.dumps({k:m['flags'](u,k) for k in ('c','cpp')}))")
            flags = subprocess.run([sys.executable, '-B', '-c', code], cwd=tree, capture_output=True, text=True)
            self.assertEqual(flags.returncode, 0, flags.stderr)
            self.assertNotEqual(json.loads(flags.stdout), proposal['profile'])
            self.assertNotIn('-fpic', json.loads(flags.stdout)['c'])
            self.assertNotIn('-fpic', json.loads(flags.stdout)['cpp'])


if __name__ == '__main__':
    unittest.main()
