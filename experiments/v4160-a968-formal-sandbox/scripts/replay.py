#!/usr/bin/env python3
"""Copy current inputs and demonstrate A968 provenance boundary without modifying them."""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
REFERENCE_TREE = ROOT / 'experiments/v4160-a968-provenance-integration/tree'
CLANG = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def validate_replay(result, comparisons):
    expected = {'passed': True, 'mode': 'read-only-replay', 'comparisons': comparisons, 'target_execution': False}
    if (type(result) is not dict or result.keys() != expected.keys() or
            any(type(result[key]) is not type(value) or result[key] != value
                for key, value in expected.items())):
        raise ValueError('unexpected replay output')

def main():
    if len(sys.argv) != 2 or Path(sys.argv[1]).name != sys.argv[1] or sys.argv[1] in ('.', '..'):
        raise SystemExit('usage: replay.py NEW_RUN_NAME')
    out = HERE / sys.argv[1]
    out.mkdir(exist_ok=False)
    tree = out / 'tree'
    tree.mkdir()
    inventory = {}
    # Prior experiment supplies only the dependency path list, not file contents.
    for folder in ('src', 'scripts'):
        shutil.copytree(ROOT / folder, tree / folder, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for folder in ('experiments', 'analysis'):
        for hint in (REFERENCE_TREE / folder).rglob('*'):
            if not hint.is_file(): continue
            rel = hint.relative_to(REFERENCE_TREE)
            source, dest = ROOT / rel, tree / rel
            if not source.is_file(): raise FileNotFoundError(str(source))
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest)
    for path in tree.rglob('*'):
        if path.is_file(): inventory[path.relative_to(tree).as_posix()] = sha(path)
    (out / 'input-sha256.json').write_text(json.dumps(inventory, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    def run(label, args, cwd=tree, negative=False):
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
        (out / (label+'.json')).write_text(json.dumps({'command': list(map(str,args)), 'returncode':p.returncode, 'stdout':p.stdout, 'stderr':p.stderr}, indent=2)+'\n', encoding='utf-8')
        expected = 'ValueError: Source hash: src/native/receive/state_leaf_reads.c'
        if negative:
            if p.returncode == 0 or not p.stderr.rstrip().endswith('\n' + expected):
                raise SystemExit(label + ': expected curated source hash mismatch; see receipt')
        elif p.returncode != 0:
            raise SystemExit(label + ': failed; see receipt')
        return p.stdout
    python = sys.executable
    run('01-metadata', [python, '-B', str(tree/'scripts/verify-curated-source.py')])
    # Use reviewed prototype unchanged, but rooted entirely in the copied tree.
    proto = tree/'experiments/v4160-a968-derived-provenance/prototype.py'
    proto.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT/'experiments/v4160-a968-derived-provenance/prototype.py', proto)
    run('02-derived', [python, '-B', str(proto), 'attempt'])
    run('03-derived-audit', [python, '-B', str(proto), '--audit', 'attempt'])
    # Attempt baseline full validator with unchanged guard in the sandbox.
    baseline_output = run('04-full-baseline', [python, '-B', str(tree/'scripts/verify-curated-source.py'), '--tool-dir', str(CLANG)])
    try:
        baseline = json.loads(baseline_output)
        receipt = Path(baseline['receipt'])
        if baseline['passed'] is not True or baseline['mode'] != 'actual-object-comparison' or not receipt.is_absolute() or not receipt.is_file():
            raise ValueError('invalid baseline or missing receipt')
        record = json.loads(receipt.read_text(encoding='utf-8'))
        if type(baseline['comparisons']) is not int or baseline['comparisons'] != len(record['results']):
            raise ValueError('baseline comparison count mismatch')
    except (ValueError, KeyError, TypeError, OSError) as exc:
        raise SystemExit('04-full-baseline: invalid output or receipt: ' + str(exc))
    run('05-aggregate-baseline', [python, '-B', str(tree/'scripts/verify-source-aggregate.py'), '--tool-dir', str(CLANG), '--out', str(out/'aggregate-baseline'), '--compact-map'])
    # Deliberately try the split without changing the manifest or weakening its checks.
    # This is an expected failed integration, not a derived-origin implementation.
    derived = proto.parent/'attempt/derived/origin.c'
    negative_tree = out/'negative-tree'
    shutil.copytree(tree, negative_tree)
    shutil.copyfile(derived, negative_tree/'src/native/receive/state_leaf_reads.c')
    run('06-integrated-validator-attempt', [python, '-B', str(negative_tree/'scripts/verify-curated-source.py'), '--tool-dir', str(CLANG)], cwd=negative_tree, negative=True)
    run('07-derived-reaudit', [python, '-B', str(proto), '--audit', 'attempt'])
    replay_output = run('08-full-baseline-replay', [python, '-B', str(tree/'scripts/verify-curated-source.py'), '--replay', str(receipt)])
    try:
        result = json.loads(replay_output)
        validate_replay(result, baseline['comparisons'])
    except (ValueError, TypeError) as exc:
        raise SystemExit('08-full-baseline-replay: invalid output: ' + str(exc))
    print('Recorded stages in', out)

if __name__ == '__main__': main()
