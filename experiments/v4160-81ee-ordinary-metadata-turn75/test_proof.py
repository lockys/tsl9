#!/usr/bin/env python3
import sys
if not sys.flags.isolated:
    sys.stderr.write('requires Python -I\n')
    raise SystemExit(2)
sys.dont_write_bytecode = True
import ast
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PROOF = 'experiments/v4160-81ee-ordinary-metadata-turn75/proof.py'
INPUTS = ('scripts/verify-curated-source.py', 'src/source-manifest.json',
          'experiments/tsl9-control-gates/src/control_gates.v1.c',
          'src/native/receive/control_gates.c',
          'experiments/v4160-81ee-pure-c-candidate-turn73/leaf.c',
          'src/source-build-manifest.json')

def run(root, flag, *args):
    p = subprocess.run([sys.executable, '-I', flag, str(root / PROOF), *args], capture_output=True, text=True)
    if p.returncode != 1:
        raise RuntimeError((p.returncode, p.stderr))
    result = json.loads(p.stdout)
    if result['passed'] is not False or result['before'] != result['actual'] or result['actual'] != result['after']:
        raise RuntimeError('invalid status or snapshots')
    return result

def main():
    for flag in ('-B', '-OB'):
        result = run(ROOT, flag)
        if not result['local_bounded_checks'] or result['full_guard_semantics_proven'] or not all(result['checks'].values()):
            raise RuntimeError(result)
        bad = run(ROOT, flag, 'unexpected')
        if bad['local_bounded_checks'] or not bad['error']:
            raise RuntimeError('argument rejection')
    p = subprocess.run([sys.executable, '-B', str(ROOT / PROOF)], capture_output=True, text=True)
    if p.returncode != 2 or 'requires Python -I' not in p.stderr:
        raise RuntimeError('isolation guard')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for path in (PROOF, *INPUTS):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, target)
        guard = root / INPUTS[0]
        original = guard.read_text(encoding='utf-8')
        for kind in ('remove', 'conditional', 'late'):
            tree = ast.parse(original)
            main_fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
            call = main_fn.body.pop(5)
            if kind == 'conditional':
                main_fn.body.insert(5, ast.If(test=ast.Constant(value=True), body=[call], orelse=[]))
            elif kind == 'late':
                main_fn.body.insert(6, call)
            guard.write_text(ast.unparse(ast.fix_missing_locations(tree)), encoding='utf-8')
            for flag in ('-B', '-OB'):
                result = run(root, flag)
                if result['checks'].get('bounded_main_ast') is not False or result['local_bounded_checks']:
                    raise RuntimeError(('main mutation accepted', kind, result))
        guard.write_text('def metadata(:\n', encoding='utf-8')
        for flag in ('-B', '-OB'):
            result = run(root, flag)
            if result['local_bounded_checks'] or not result['error']:
                raise RuntimeError('malformed guard accepted')
        (root / INPUTS[0]).unlink()
        result = run(root, '-B')
        if result['local_bounded_checks'] or not result['error'] or 'error' not in result['actual'][INPUTS[0]]:
            raise RuntimeError('missing guard accepted')
    print('CLI and failure snapshots OK')

if __name__ == '__main__':
    main()
