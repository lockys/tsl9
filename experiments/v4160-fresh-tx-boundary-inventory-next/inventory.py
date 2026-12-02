#!/usr/bin/env python3
"""Offline fresh-object TX boundary inventory; all build products are temporary."""
import ast
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')

def load_dependencies():
    sys.path.insert(0, str(ROOT / 'experiments/v4160-105c4-real-object-contract-next'))
    import dispatcher_full_direct as direct
    return (direct, runpy.run_path(str(ROOT / 'experiments/v4160-symbolic-direct-full-next/survey_tx.py')),
            runpy.run_path(str(ROOT / 'experiments/v4160-tx-split-symbol-compat-next/verify.py')))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inbound(obj, names, excluded=()):
    return [{'owner': r['owner'], 'offset': r['offset'], 'type': r['type'],
             'addend': r['addend'], 'symbol': r['symbol']} for r in obj.relocations
            if r['owner'] not in excluded and r['symbol']['name'] in names]


def identity_counts(rows):
    return Counter(json.dumps({k: r[k] for k in ('owner', 'offset', 'type', 'addend', 'symbol')}, sort_keys=True) for r in rows)


def check_inbound_identity(named, section):
    a, b = identity_counts(named), identity_counts(section)
    require(a == b, 'name-based and section-based inbound identities differ: ' +
            json.dumps({'name_only': list((a - b).elements()), 'section_only': list((b - a).elements())}))


def candidate_relocations(obj):
    rows = []
    for r in obj.relocations:
        index = r['symbol']['index']
        if 0 < index < len(obj.sections):
            target = obj.sections[index]['name']
            category = 'same_section' if target == r['owner'] else 'cross_section'
        else:
            target = None
            category = 'unknown'
        rows.append({**r, 'target_section': target, 'category': category,
                     'semantic_target': 'unknown'})
    return rows


def witness_relocations(obj, witnesses, names):
    rows = []
    for r in obj.relocations:
        name = r['symbol']['name']
        # No relocation semantics are assumed: even a known symbol and addend
        # do not establish the effective target for every RISC-V relocation.
        rows.append({**r, 'matches_witness_name': name in witnesses,
                     'matches_tx_symbol_name': name in names,
                     'witness_address': witnesses.get(name),
                     'effective_target': None, 'tx_membership': 'unknown',
                     'reason': 'relocation semantics not implemented'})
    return rows


def execute(work):
    direct, S, C = load_dependencies()
    # Snapshot relevant local inputs before and after the build; this is not a
    # complete compiler dependency closure or a trusted provenance manifest.
    paths = set(p for p in (ROOT / 'src').rglob('*') if p.is_file())
    paths.update(p for p in (ROOT / 'scripts').rglob('*.py') if p.is_file())
    for folder in ('v4160-105c4-real-object-contract-next', 'v4160-symbolic-direct-full-next',
                   'v4160-tx-split-symbol-compat-next', 'v4160-105c4-closure-next'):
        paths.update(p for p in (ROOT / 'experiments' / folder).rglob('*') if p.is_file() and p.suffix in ('.py', '.c', '.h', '.inc'))
    paths.update([Path(__file__), TOOLS / 'clang.exe', TOOLS / 'ld.lld.exe', TOOLS / 'llvm-objcopy.exe',
                  C['IMAGE']])
    pins = {str(p): sha(p) for p in sorted(paths)}
    baseline = work / 'aggregate'
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    cmd = [sys.executable, '-B', str(ROOT / 'scripts/verify-source-aggregate.py'), '--compact-map', '--tool-dir', str(TOOLS), '--out', str(baseline)]
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    require(p.returncode == 0, 'fresh aggregate build failed: ' + p.stderr[-2000:] + p.stdout[-1000:])
    build = json.loads(p.stdout)
    require(build.get('passed') is True, 'aggregate verification did not pass')
    mapping = json.loads((ROOT / 'src/compact-layout.json').read_text(encoding='utf-8'))
    tree = ast.parse(C['PROFILE'].read_text(encoding='utf-8'))
    assigns = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    context = {'__builtins__': {}, 'range': range, 'str': str}
    context['allowed'] = eval(compile(ast.Expression(assigns['allowed']), '<profile>', 'eval'), context)
    common = eval(compile(ast.Expression(assigns['common']), '<profile>', 'eval'), context)
    profiles = {}
    def observe(mode, fragments, internal, external, directory, ELF):
        stock = baseline / ('NOT-FLASHABLE-unplaced-' + mode + '.o')
        obj = ELF(stock)
        case = S['inventory'](obj, mapping)
        projected = C['projected'](case)
        tx = directory / ('inventory-tx-' + mode + '.o')
        flags = [*common, '-x', 'c++' if mode == 'cpp' else 'c', '-std=c++17' if mode == 'cpp' else '-std=c11'] + (['-fno-exceptions'] if mode == 'cpp' else [])
        p = subprocess.run([str(TOOLS / 'clang.exe'), *flags, '-c', str(C['SOURCE']), '-o', str(tx)], capture_output=True, text=True, timeout=120)
        require(p.returncode == 0, 'candidate compile failed: ' + p.stderr[-2000:])
        candidate = ELF(tx)
        C['check_symbols'](candidate, projected)
        mutant = dict(projected)
        first = next(iter(mutant))
        value = mutant[first]
        mutant[first] = (value[0] + 2, *value[1:])
        try:
            C['check_symbols'](candidate, mutant)
        except ValueError:
            pass
        else:
            raise ValueError('wrong candidate symbol offset not detected')
        names = set(projected)
        txnames = {r['name'] for r in case['sections']}
        incoming = inbound(obj, names, txnames)
        check_inbound_identity(incoming, case['incoming'])
        witnesses = {**internal, **external}
        tx_witnesses = {name: address for name, address in witnesses.items() if S['LO'] <= address < S['HI']}
        fragment_rows = []
        for f in fragments:
            fragment = ELF(f['obj'])
            fragment_rows.append({'start': f['start'], 'size': f['size'], 'section': f['section'], 'sha256': sha(f['obj']), 'witness_relocations': witness_relocations(fragment, witnesses, names)})
        require(len(fragment_rows) == 85, 'fragment count')
        profiles[mode] = {'stock_sha256': sha(stock), 'stock_candidate_aliases_sha256': sha(baseline / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o')), 'candidate_sha256': sha(tx), 'sections': case['sections'],
                          'owner_symbols': case['symbols'], 'projected_symbols': projected,
                          'candidate_compatible_with_stock_projection': True, 'fragment_witness_names_missing_from_candidate': sorted(set(tx_witnesses) - {s['name'] for s in candidate.symbols if s['index'] != 0}), 'wrong_symbol_offset_rejected': True, 'stock_inbound': incoming,
                          'stock_internal_same_section': [r for r in case['internal'] if r['owner'] == r['target_section']],
                          'stock_internal_cross_section': [r for r in case['internal'] if r['owner'] != r['target_section']],
                          'stock_outgoing': case['outgoing'], 'candidate_relocations': candidate_relocations(candidate),
                          'tx_address_witnesses': tx_witnesses, 'fragments': fragment_rows}
        return {'inventoried': True}
    result = direct.experiment(observe)
    require(set(profiles) == {'c', 'cpp'}, 'missing profiles')
    require(all(sha(Path(path)) == digest for path, digest in pins.items()), 'snapshotted input changed during run')
    return {'status': 'FRESH_OBJECT_INVENTORY_ONLY', 'passed': False, 'input_sha256': pins, 'profiles': profiles,
            'dispatcher_controls': result['profiles'],
            'limitations': ['All parsed fragment relocations are listed with witness and TX symbol name-match flags; effective targets and TX membership are unknown because relocation semantics are not implemented, including for unmatched names. Witness addresses are not provider ownership proof. Fixed-offset, indirect and unrepresented references may be missed.', 'Aggregate and dispatcher fragments are inventoried separately, not as a placed combined graph.', 'No firmware integration, runtime, ABI, flashability or complete transitive input provenance is established.']}


def main():
    try:
        with tempfile.TemporaryDirectory(prefix='v4160-fresh-boundary-') as tmp:
            result = execute(Path(tmp))
    except Exception as e:
        print(json.dumps({'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'error': str(e)}, indent=2))
        return 1
    print(json.dumps(result, indent=2))
    return 0

if __name__ == '__main__':
    sys.exit(main())
