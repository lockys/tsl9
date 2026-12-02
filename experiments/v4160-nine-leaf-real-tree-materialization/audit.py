"""Pinned local proof + reviewed materializer; never execute candidate contents."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PROOF = ROOT / 'experiments/v4160-nine-leaf-tree-delta-proof/audit.py'
MATERIALIZER = ROOT / 'experiments/v4160-nine-leaf-tree-materialization/audit.py'
PINS = {PROOF: '8fbadedbfc6f3b0249ffca248e19744cf0d8ed769266a4234725a18d4f816175',
        MATERIALIZER: 'c45c1f0722dfb9389c48070cbd17c34b12d1e8d15c608bed509387ddf5237a97'}
DEPENDENCIES = [PROOF, MATERIALIZER,
    ROOT / 'experiments/v4160-seven-leaf-fresh-rebuild/tree-inventory.json',
    ROOT / 'experiments/v4160-nine-leaf-source-prep/probe.py',
    ROOT / 'experiments/v4160-10402-pure-c/leaf.c',
    ROOT / 'experiments/v4160-10408-pure-c/leaf.c',
    ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree/src/source-build-manifest.json',
    ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree/scripts/verify-source-aggregate.py',
    ROOT / 'experiments/v4160-nine-leaf-build-attempt/probe.py',
    ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin']
BASE = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_reviewed(path, raw):
    if sha(raw) != PINS[path]:
        raise ValueError('dependency pin: ' + str(path))
    namespace = {'__file__': str(path), '__name__': '_reviewed_dependency_'}
    exec(compile(raw, str(path), 'exec'), namespace)
    return namespace


def snapshot(proof):
    return ({str(p): p.read_bytes() for p in DEPENDENCIES}, proof['read_tree'](BASE))


def run():
    # Only these two reviewed audit modules are executed, from the exact pinned bytes.
    initial_scripts = {p: p.read_bytes() for p in PINS}
    proof = load_reviewed(PROOF, initial_scripts[PROOF])
    mat = load_reviewed(MATERIALIZER, initial_scripts[MATERIALIZER])
    before = snapshot(proof)
    if any(before[0][str(p)] != raw for p, raw in initial_scripts.items()):
        raise ValueError('dependency changed before snapshot')
    try:
        tree, inv, prep = proof['load']()
        if tree != before[1]:
            raise ValueError('baseline snapshot changed')
        candidate = proof['model'](tree, prep)
        changed, added = proof['compare'](tree, candidate, prep)
        units = proof['units'](tree, candidate, prep)
        if len(candidate) != 442:
            raise ValueError('candidate count')
        mat['validate'](candidate.items())
        with tempfile.TemporaryDirectory(prefix='nine-leaf-') as tmp:
            frozen = mat['materialize'](tmp, candidate.items())
            mat['verify'](tmp, frozen.items())
            # Explicit independent readback hashes as well as materializer byte checks.
            for name, data in frozen.items():
                actual = Path(tmp).joinpath(*name.split('/')).read_bytes()
                if actual != data or sha(actual) != sha(data):
                    raise ValueError('readback mismatch: ' + name)
        return {'baseline_files': len(tree), 'candidate_files': len(candidate),
                'changed': changed, 'added': added, 'units': len(units),
                'materialization_checks_passed': True}
    finally:
        if snapshot(proof) != before:
            raise ValueError('dependency snapshot changed')


def main():
    result = {'passed': False, 'materialization_checks_passed': False,
              'optimize': sys.flags.optimize}
    try:
        result.update(run())
        result['reason'] = 'FAIL-CLOSED: unchanged manifest and guards; no build approval'
    except (ValueError, OSError, KeyError, TypeError) as exc:
        result['reason'] = str(exc)
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
