#!/usr/bin/env python3
"""Read-only dependency investigation; never invoke a compiler or build script."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
PROOF = ROOT / 'experiments/v4160-nine-leaf-tree-delta-proof/audit.py'
PROOF_PIN = '8fbadedbfc6f3b0249ffca248e19744cf0d8ed769266a4234725a18d4f816175'
SOURCE = 'src/native/init_mask/init_mask.c'
HEADER = 'src/native/irq/native_io.h'
MACRO = 'TSL9_IRQ_REGISTERS_HOST_TEST'


def macro_option_state(flags):
    """Inspect ordered direct -D/-U options, not implicit driver or environment flags."""
    if not isinstance(flags, list) or any(not isinstance(f, str) for f in flags):
        raise ValueError('invalid profile flags')
    state = 'unspecified'
    i = 0
    while i < len(flags):
        flag = flags[i]
        if flag.startswith(('-D', '-U')):
            op, arg = flag[1], flag[2:]
            if not arg:
                i += 1
                if i == len(flags):
                    raise ValueError('missing argument for -' + op)
                arg = flags[i]
            name = arg.split('=', 1)[0]
            if op == 'D' and '(' in name:
                base = name.split('(', 1)[0]
                if base == MACRO:
                    # Conservatively count even malformed parameter lists as a definition.
                    state = 'defined'
                    i += 1
                    continue
                raise ValueError('function-like -D unsupported by audit policy: ' + arg)
            if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', name) or (op == 'U' and '=' in arg):
                raise ValueError('invalid -' + op + ' argument: ' + arg)
            if name == MACRO:
                state = 'defined' if op == 'D' else 'undefined'
        i += 1
    return state


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect(tree):
    manifest = json.loads(tree['src/source-build-manifest.json'])
    matches = [u for u in manifest['native_units'] if u['name'] == 'init-mask']
    if matches != [{'curated_unit': SOURCE, 'name': 'init-mask', 'profile': 'irq-bank'}]:
        raise ValueError('unit identity changed')
    profile = manifest['code_profiles']['irq-bank']
    states = {lang: macro_option_state(profile[lang]) for lang in ('c', 'cpp')}
    for lang, state in states.items():
        if state == 'defined':
            raise ValueError('profile ' + lang + ' defines ' + MACRO)
    source, header = tree[SOURCE], tree[HEADER]
    includes = lambda b: re.findall(rb'^\s*#\s*include\s*([^\r\n]+)', b, re.M)
    if includes(source) != [b'<stdint.h>', b'"../irq/native_io.h"']:
        raise ValueError('source includes changed')
    if includes(header) != [b'<stdint.h>', b'"test_io.h"']:
        raise ValueError('header includes changed')
    for path, expected in ((SOURCE, 'a0523410a35c47575e5a3f7e3ed008fa1e5ef9b024f09c6a283250f1d936b562'),
                           (HEADER, 'f98eda2e291d585b086f5e65cd4d8816855e7819350f7b93dd6002bb430a3d2e')):
        if sha(tree[path]) != expected:
            raise ValueError('tree bytes changed: ' + path)
    return {'unit': matches[0], 'verified_tree_bytes': {
        p: {'sha256': sha(tree[p]), 'size': len(tree[p])}
        for p in (SOURCE, HEADER, 'src/source-build-manifest.json')},
        'profile_flags': profile,
        'host_test_macro_direct_options': states,
        'include_edges': [
            {'from': SOURCE, 'include': '<stdint.h>', 'status': 'unclosed: compiler resource header not historically pinned'},
            {'from': SOURCE, 'include': '../irq/native_io.h', 'status': 'verified tree bytes'},
            {'from': HEADER, 'include': '<stdint.h>', 'status': 'unclosed: compiler resource header not historically pinned'},
            {'from': HEADER, 'include': 'test_io.h', 'status': 'conditional on TSL9_IRQ_REGISTERS_HOST_TEST; direct profile options inspected; activation cannot be determined without independently closing preprocessing environment and full argv'}],
        'gaps': ['Historical resource stdint.h bytes and compiler builtin macros/search paths are not pinned by the tree inventory; transitive conditional include_next cannot be independently closed.',
                 'The local manifest profile is not authorization; exact compiler identity, environment and flags remain to be independently verified.',
                 'Same-name seven baseline C and C++ objects need independently pinned identities and section/relocation bounds; no expected values may be learned from fresh outputs.'],
        'compiler_invoked': False, 'dependency_closure': False, 'passed': False}


def run():
    raw = PROOF.read_bytes()
    if sha(raw) != PROOF_PIN:
        raise ValueError('tree proof pin mismatch')
    ns = {'__name__': '_pinned_tree_proof_', '__file__': str(PROOF)}
    exec(compile(raw, str(PROOF), 'exec'), ns)
    tree, inv, prep = ns['load']()
    candidate = ns['model'](tree, prep)
    ns['compare'](tree, candidate, prep)
    units = ns['units'](tree, candidate, prep)
    if units.get('init-mask') != SOURCE:
        raise ValueError('candidate unit mapping mismatch')
    return inspect(candidate)


def report(snapshot=None):
    """Produce the same fail-closed report for a supplied snapshot or the pinned tree."""
    try:
        return run() if snapshot is None else inspect(snapshot)
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        return {'passed': False, 'dependency_closure': False, 'compiler_invoked': False, 'error': str(exc)}


def main():
    result = report()
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
