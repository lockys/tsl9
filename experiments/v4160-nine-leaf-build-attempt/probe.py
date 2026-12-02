#!/usr/bin/env python3
"""Isolated exploratory build, never a formal build approval."""
import argparse
import difflib
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
AUDIT = ROOT / 'experiments/v4160-eight-leaf-tree-declaration-proof/audit.py'
PREP = ROOT / 'experiments/v4160-nine-leaf-source-prep/probe.py'
TOOLS = Path.home() / 'AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'

def sha(b): return hashlib.sha256(b).hexdigest()
def load(path, pin, name):
    raw = path.read_bytes()
    if sha(raw) != pin: raise ValueError('dependency pin mismatch: ' + str(path))
    import types
    obj = types.ModuleType(name)
    obj.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), obj.__dict__)
    return obj

def once(raw, old, new, label):
    if raw.count(old) != 1: raise ValueError('replacement count: ' + label)
    return raw.replace(old, new, 1)

def inventory(root):
    result = {}
    for p in root.rglob('*'):
        s = p.lstat()
        if p.is_symlink() or getattr(s, 'st_file_attributes', 0) & 0x400: raise ValueError('reparse path: ' + str(p))
        if p.is_file(): result[p.relative_to(root).as_posix()] = sha(p.read_bytes())
        elif not p.is_dir(): raise ValueError('special path: ' + str(p))
    return result

def make_patch(originals, changed):
    """Byte-preserving unified diff; absent originals represent new files."""
    for side, files in (('old', originals), ('new', changed)):
        for name, data in files.items():
            if not isinstance(name, str) or any(
                not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*', part)
                or part.endswith('.')
                or re.fullmatch(r'(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])', part.split('.')[0])
                for part in name.split('/')
            ):
                raise ValueError(f'{side} file has unsafe path: {name}')
            if data and not data.endswith(b'\n'):
                raise ValueError(f'{side} file lacks final LF: {name}')
            if b'\0' in data or b'\r' in data.replace(b'\r\n', b''):
                raise ValueError(f'{side} file contains NUL or bare CR: {name}')
            try:
                data.decode('utf-8', errors='strict')
            except UnicodeDecodeError as exc:
                raise ValueError(f'{side} file is not valid UTF-8: {name}') from exc
    result = []
    for name in sorted(changed, key=lambda n: (n not in originals and not changed[n], n)):
        old = originals.get(name)
        if old is None and not changed[name]:
            # Unified diff has no hunk for an empty new file; git metadata does.
            def git_quote(path):
                return b'"' + b''.join(bytes([c]) if 32 <= c < 127 and c not in (34, 92)
                                       else ('\\%03o' % c).encode() for c in path.encode()) + b'"'
            result.append(b'diff --git ' + git_quote('eight/' + name) + b' ' +
                          git_quote('nine/' + name) + b'\nnew file mode 100644\nindex 0000000..e69de29\n')
            continue
        result.extend(difflib.diff_bytes(
            difflib.unified_diff, (old or b'').splitlines(keepends=True),
            changed[name].splitlines(keepends=True),
            fromfile=(('eight/' + name) if old is not None else '/dev/null').encode(),
            tofile=('nine/' + name).encode()))
    return b''.join(result)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    # Hard fail closed: no input traversal, output creation, dependency load or child.
    print(json.dumps({'passed': False, 'stage': 'disabled',
                      'error': 'execution disabled: build provenance and path protections not verified'}), file=sys.stderr)
    return 1
    out = Path(os.path.abspath(args.out))
    if out.parent != HERE or out.exists() or out.is_symlink(): raise ValueError('new direct-child output required')
    out.mkdir()
    report = {'passed': False, 'optimize': sys.flags.optimize, 'stage': 'initial', 'formal_build': False}
    try:
        audit = load(AUDIT, '887639723507e8f1e940ad4e54b5e63ecd66951df27fe37ffb32366adea15d34', 'audit')
        prep = load(PREP, '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d', 'prep')
        # All dependency pins above are local observations, not historical authorization.
        expected = audit.pins()
        audit.compare(audit.BASE, audit.EIGHT, expected)
        report['stage'] = 'eight delta checked'
        report['baseline_files'] = len(expected)
        prep.reference(prep.REFERENCE.read_bytes())
        if sha(prep.PURE.read_bytes()) != prep.PURE_SHA: raise ValueError('pure leaf pin')
        with tempfile.TemporaryDirectory(prefix='v4160-nine-leaf-') as temp:
            temp = Path(temp)
            tree = temp / 'tree'
            shutil.copytree(audit.BASE, tree)
            if inventory(tree) != expected: raise ValueError('copy inventory mismatch')
            # Copy only the five independently checked eight-leaf delta paths.
            for name in (audit.SOURCE, audit.LEAF, audit.MANIFEST, audit.SUPPORT, audit.AGGREGATE):
                (tree / name).write_bytes((audit.EIGHT / name).read_bytes())
            audit.compare(audit.BASE, tree, expected)
            before = inventory(tree)
            originals = {p: (tree / p).read_bytes() for p in (audit.SOURCE, audit.MANIFEST, audit.SUPPORT, audit.AGGREGATE)}
            raw = (tree / prep.SOURCE).read_bytes()
            candidate = prep.transform(raw)
            prep.validate_candidate(raw, candidate, prep.LEAF)
            (tree / prep.SOURCE).write_bytes(candidate)
            (tree / prep.LEAF_PATH).write_bytes(prep.LEAF)
            mfpath = tree / audit.MANIFEST
            m = audit.strict(mfpath.read_bytes())
            files = [x for x in m['files'] if x['destination'] == prep.SOURCE]
            units = [x for x in m['native_units'] if x['curated_unit'] == prep.SOURCE]
            if len(files) != 1 or len(units) != 1 or files[0]['sha256'] != sha(raw): raise ValueError('manifest source mismatch')
            if any(x['destination'] == prep.LEAF_PATH for x in m['files']) or any(x['curated_unit'] == prep.LEAF_PATH for x in m['native_units']): raise ValueError('manifest leaf exists')
            files[0]['sha256'] = sha(candidate)
            m['files'].append({'destination': prep.LEAF_PATH, 'sha256': sha(prep.LEAF)})
            m['native_units'].append({'curated_unit': prep.LEAF_PATH, 'name': 'state-leaf-10402', 'profile': units[0]['profile']})
            old_manifest = mfpath.read_bytes()
            newline = '\r\n' if b'\r\n' in old_manifest else '\n'
            new_manifest = (json.dumps(m, indent=2) + '\n').replace('\n', newline).encode()
            mfpath.write_bytes(new_manifest)
            support = tree / audit.SUPPORT
            data = support.read_bytes()
            for a,b in ((sha(old_manifest),sha(new_manifest)),('len(files) != 181','len(files) != 182'),("len(data['native_units']) != 133","len(data['native_units']) != 134"),("'"+audit.LEAF+"') else []", "'"+audit.LEAF+"', '"+prep.LEAF_PATH+"') else []")):
                data = once(data,a.encode(),b.encode(),'support '+a)
            support.write_bytes(data)
            ag = tree / audit.AGGREGATE
            data = ag.read_bytes()
            for a,b in (('if len(objects) != 148:', 'if len(objects) != 149:'), ("'tsl9_witness_10408'))", "'tsl9_witness_10408', 'tsl9_witness_10402'))")):
                data = once(data,a.encode(),b.encode(),'aggregate '+a)
            # Record only invocations through this helper, not an OS-wide trace.
            data = once(data, b'def run(args):', b'import threading\n_argv_lock = threading.Lock()\ndef run(args):', 'argv lock')
            needle = b'    result = subprocess.run([str(x) for x in args], capture_output=True, text=True)'
            replacement = b'''    import os\n    with _argv_lock:\n        with open(os.environ['V4160_ARGV_LOG'], 'a', encoding='utf-8') as trace:\n            trace.write(json.dumps([str(x) for x in args]) + '\\n')\n    result = subprocess.run([str(x) for x in args], capture_output=True, text=True)'''
            data = once(data, needle, replacement, 'argv instrumentation')
            ag.write_bytes(data)
            after = inventory(tree)
            targets = {prep.SOURCE,prep.LEAF_PATH,audit.MANIFEST,audit.SUPPORT,audit.AGGREGATE}
            if set(after) != set(before) | {prep.LEAF_PATH} or any(after[p] != before[p] for p in before if p not in targets): raise ValueError('nine non-target inventory mismatch')
            (out / 'eight-inventory.json').write_text(json.dumps(before, indent=2, sort_keys=True)+'\n')
            (out / 'nine-inventory.json').write_text(json.dumps(after, indent=2, sort_keys=True)+'\n')
            (out / 'delta.json').write_text(json.dumps({'changed': {p: {'before': before.get(p), 'after': after[p]} for p in sorted(targets)}, 'argv_instrumentation': 'aggregate run helper only', 'local_pins_not_approval': True}, indent=2)+'\n')
            (out / 'nine-delta.patch').write_bytes(make_patch(
                originals, {p: (tree / p).read_bytes() for p in targets}))
            report.update(stage='building', eight_source_sha256=sha(raw), nine_source_sha256=sha(candidate), leaf_sha256=sha(prep.LEAF), reference_sha256=prep.REF_SHA, non_target_match=True, temp=str(temp))
            env = os.environ.copy(); env['V4160_ARGV_LOG'] = str(out / 'argv.jsonl')
            command = [sys.executable, *(['-O'] if sys.flags.optimize else []), '-B', str(ag), '--tool-dir', str(TOOLS), '--out', str(temp / 'build'), '--compact-map']
            report['tools_sha256'] = {n: sha((TOOLS / n).read_bytes()) for n in ('clang.exe', 'ld.lld.exe', 'llvm-objcopy.exe')}
            result = subprocess.run(command, capture_output=True, text=True, env=env)
            (out / 'child-stdout.txt').write_text(result.stdout, encoding='utf-8')
            (out / 'child-stderr.txt').write_text(result.stderr, encoding='utf-8')
            report.update(stage='build finished', child_argv=command, child_exit=result.returncode, child_stdout=result.stdout, child_stderr=result.stderr, argv_scope='run helper only; not full process trace')
            if result.returncode == 0:
                (out / 'build-inventory.json').write_text(json.dumps(inventory(temp / 'build'), indent=2, sort_keys=True)+'\n')
    except (ValueError, OSError, KeyError, TypeError) as e:
        report['error'] = str(e)
    (out / 'failure.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 1
if __name__ == '__main__':
    sys.dont_write_bytecode = True
    try: sys.exit(main())
    except Exception as e:
        print(json.dumps({'passed': False, 'error': str(e)}), file=sys.stderr)
        sys.exit(1)
