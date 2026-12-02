#!/usr/bin/env python3
"""Toy-only import experiment. Never executes the repository generator."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
# This is the entire executable payload, not read from scripts/ or the candidate.
TOY = b'''import sys
import json
print(json.dumps({"path": sys.path, "optimize": sys.flags.optimize, "json_file": getattr(json, "__file__", None)}))
'''
TOY_SHA256 = '3e5ca1554bbd4b63a9a2162e90be768ede1148732829ee2c4ae288e1b6448458'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_payload(data):
    if digest(data) != TOY_SHA256:
        raise ValueError('driver bytes not pinned')
    tree = ast.parse(data)
    imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
    if len(imports) != 2 or any(n not in tree.body for n in imports):
        raise ValueError('nested or unexpected imports')
    if [n.names[0].name for n in imports if isinstance(n, ast.Import) and len(n.names) == 1] != ['sys', 'json']:
        raise ValueError('unexpected imports')


def preflight(folder):
    # Reject every extra entry, including directories, caches, and non-Python files.
    entries = list(folder.iterdir())
    if len(entries) != 1 or entries[0].name != 'driver.py' or entries[0].is_symlink() or not entries[0].is_file():
        raise ValueError('temporary directory is not the exact allowlist')
    data = entries[0].read_bytes()
    check_payload(data)
    return data


def inventory():
    result = {}
    for name in ('scripts/generate-source-build-manifest.py', 'scripts/verify-curated-source.py'):
        data = (ROOT / name).read_bytes()
        tree = ast.parse(data, filename=name)
        imports = []
        calls = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                imports.append({'line': node.lineno, 'statement': ast.unparse(node)})
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == 'runpy':
                calls.append({'line': node.lineno, 'expression': ast.unparse(node)})
        result[name] = {'sha256': digest(data), 'imports': imports, 'runpy_calls': calls}
    return result


def experiment(*, _fixture=None):
    check_payload(TOY)
    checks = {}
    with tempfile.TemporaryDirectory(prefix='a968-toy-') as tmp:
        base = Path(tmp)
        folder = base / 'allowed'
        folder.mkdir()
        driver = folder / 'driver.py'
        driver.write_bytes(TOY)
        marker = base / 'sentinel'
        sentinel = ("from pathlib import Path\nPath(%r).write_text('executed')\n" % str(marker)).encode()
        # Shadow files are outside the exact allowlist and in child cwd. They must
        # never be imported; -I behavior is measured rather than presumed.
        (base / 'json.py').write_bytes(sentinel)
        for label, relative, payload in [('extra_py', 'json.py', sentinel), ('extra_pyc', 'json.pyc', b'benign'), ('nested', 'helper/inner.py', sentinel)]:
            path = folder / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
            try:
                preflight(folder)
                checks[label] = False
            except ValueError:
                checks[label] = not marker.exists()
            path.unlink()
            if path.parent != folder:
                path.parent.rmdir()
        driver.write_bytes(sentinel)
        try:
            preflight(folder)
            checks['untrusted_driver'] = False
        except ValueError:
            checks['untrusted_driver'] = not marker.exists()
        driver.write_bytes(TOY)
        # Private test seam: only mutates this disposable toy directory before
        # the same final preflight used by the actual child-launch path.
        if _fixture is not None:
            _fixture(folder, marker)
        verified = preflight(folder)
        # Execute the verified in-memory bytes, not a reopened driver path.
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith('PYTHON')}
        cmd = [sys.executable, '-I', '-B'] + (['-O'] if sys.flags.optimize else []) + ['-c', verified.decode('ascii')]
        child = subprocess.run(cmd, cwd=base, env=env, capture_output=True, text=True, timeout=20)
        if child.returncode != 0 or child.stderr:
            raise RuntimeError('toy child failed: ' + child.stderr)
        observed = json.loads(child.stdout)
        checks['child_optimize'] = observed['optimize'] == sys.flags.optimize
        checks['outside_shadow_not_executed'] = not marker.exists() and bool(observed['json_file']) and Path(observed['json_file']).resolve() != (base / 'json.py').resolve()
        checks['allowlist_unchanged'] = preflight(folder) == verified
        return {'checks': checks, 'child': observed, 'child_command_flags': cmd[1:-2], 'toy_sha256': digest(verified)}


def main():
    report = {'passed': False, 'approved': False, 'real_generator_executed': False}
    try:
        report['static_direct_inventory'] = inventory()
        report['toy'] = experiment()
        report['prototype_passed'] = all(report['toy']['checks'].values())
    except Exception as exc:
        report['prototype_passed'] = False
        report['error'] = str(exc)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1


if __name__ == '__main__':
    sys.exit(main())
