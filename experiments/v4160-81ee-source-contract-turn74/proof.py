#!/usr/bin/env python3
import sys
if not sys.flags.isolated:
    sys.stderr.write('requires Python -I\n')
    raise SystemExit(2)
sys.dont_write_bytecode = True
import ast
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PINS = {
'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
'src/native/receive/control_gates.c': '9eea3fd95c0bc7c0972a805cfa6473cba39a59c31bf33c50aece8413c96dfbe7',
'src/native/receive/input_state_decoders.c': '6371472d2f45e2a9635b3f216321b87424b2aaba3ab12e161de550789f43699d',
'experiments/tsl9-control-gates/src/control_gates.v1.c': '9eea3fd95c0bc7c0972a805cfa6473cba39a59c31bf33c50aece8413c96dfbe7',
'experiments/tsl9-control-gates/spec-v1.json': '487cb1d936eb09a4d8adf5d629deaa9cc6098770eb1225e4bff0c50c4179c21f',
'experiments/tsl9-control-gates/build-v1.py': 'e36c4b963649aac84f6363c91f73f468e4d2fd7cd3149cb6f371f140c89bbc8f',
'experiments/tsl9-control-gates/derive-v1.py': '9a445b38f45dba8a609ebadeddebed5f6234b7e80d361a1c75e08f2275c5e82a',
'experiments/tsl9-control-gates/verify-source-v1.py': 'ee24375310e8fe96ae904656ff205db39601e4da56033a90fe8e009d76f5dbc4',
'scripts/verify-curated-source.py': '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
'experiments/v4160-81ee-pure-c-candidate-turn73/leaf.c': 'cef5564c6c10b95d5bac70e7400f62863776150d5e20c85af43b8c0a2545e0f4',
'experiments/v4160-81ee-pure-c-candidate-turn73/proof.py': 'e6c95a3c501e9a381ed680cf00d755218f7b84530d07a27ffddd6b8223edf11d',
}
NAME = 'tsl9_control_gates_provider_81ee'
ORIGIN = 'experiments/tsl9-control-gates/src/control_gates.v1.c'
FORMAL = 'src/native/receive/control_gates.c'
CANDIDATE = 'experiments/v4160-81ee-pure-c-candidate-turn73/leaf.c'
GUARD = 'scripts/verify-curated-source.py'


def snapshot():
    out = {}
    for path in PINS:
        try:
            raw = (ROOT / path).read_bytes()
            out[path] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        except OSError as e:
            out[path] = {'error': type(e).__name__}
    return out


def fn(text, name):
    pattern = r'(?m)^REGION void ' + re.escape(name) + r'\(void\)\n\{\n([^{}]*)\n\}'
    found = re.findall(pattern, text)
    if len(found) != 1:
        raise ValueError('function boundary: ' + name)
    return found[0]


def checks(data):
    text = lambda p: data[p].decode('utf-8')
    manifest = json.loads(data['src/source-manifest.json'])
    units = [u for u in manifest['native_units'] if u['name'] == 'control-gates']
    files = [f for f in manifest['files'] if f['destination'] == FORMAL]
    candidate = text(CANDIDATE)
    source = text(FORMAL)
    body = fn(source, NAME)
    expected = ('    REGS;\n'
                '    PORT(".option push\\n.option norvc\\nauipc a0, 0x20004\\n.option pop\\n");\n'
                '    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0xfffffce7)); LIVE;\n'
                '    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");\n'
                '    __builtin_unreachable();')
    tree = ast.parse(text(GUARD))
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'flags']
    flag_literals = [n.value for n in ast.walk(funcs[0]) if isinstance(n, ast.Constant) and isinstance(n.value, str)] if len(funcs) == 1 else []
    build_tree = ast.parse(text('experiments/tsl9-control-gates/build-v1.py'))
    main_nodes = [n for n in build_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main']
    main_source = ast.get_source_segment(text('experiments/tsl9-control-gates/build-v1.py'), main_nodes[0]) if len(main_nodes) == 1 else ''
    spec = json.loads(data['experiments/tsl9-control-gates/spec-v1.json'])
    build_manifest = json.loads(data['src/source-build-manifest.json'])
    calls = []
    for path in (FORMAL, 'src/native/receive/input_state_decoders.c'):
        s = text(path)
        for match in re.finditer(r'(?m)^REGION void (\w+)\(void\)\n\{\n([^{}]*)\n\}', s):
            for edge in re.findall(r'\.L(?:control_gates|input_state_decoders)_edge_([0-9a-f]+):[^\n]*R_RISCV_JAL,' + NAME + r'\\n', match.group(2)):
                calls.append((path, match.group(1), edge))
    return {
        'selected_formal_origin': len(units) == len(files) == 1 and units[0]['origin_unit'] == ORIGIN and units[0]['curated_unit'] == FORMAL and units[0]['profile'] == 'queue-consumer-a0-a5' and files[0]['origin'] == ORIGIN and files[0]['replacements'] == [] and data[ORIGIN] == data[FORMAL],
        'formal_exact_body': body == expected,
        'spec_source_matches_formal_origin': spec['source'] == ORIGIN and spec['profile'] == units[0]['profile'],
        'build_manifest_selects_formal': sum(u.get('name') == 'control-gates' and u.get('curated_unit') == FORMAL for u in build_manifest['native_units']) == 1,
        'candidate_exact_translation_unit': candidate == 'extern volatile unsigned char tsl9_81ee_byte;\n\nunsigned int tsl9_81ee(void)\n{\n    return tsl9_81ee_byte;\n}\n',
        'three_explicit_relocation_sites': sorted(edge for _, _, edge in calls) == ['a132', 'cd74', 'fef6'] and sum(text(p).count('R_RISCV_JAL,' + NAME) for p in (FORMAL, 'src/native/receive/input_state_decoders.c')) == 3,
        'flags_function_contains_no_relax': '-mno-relax' in flag_literals,
        'per_unit_build_calls_existing_flags': "C['flags']({'profile':S['profile']},m)" in main_source,
        'per_unit_guard_selected_source_check': "(ROOT/S['source']).read_text()==generated['source']" in main_source,
    }, calls


def main():
    before = snapshot()
    actual = snapshot()
    result, calls, error = {}, [], None
    try:
        if len(sys.argv) != 1:
            raise ValueError('unexpected arguments')
        data = {p: (ROOT / p).read_bytes() for p in PINS}
        result['actual_read_matches_snapshot'] = all(actual[p].get('sha256') == hashlib.sha256(raw).hexdigest() and actual[p].get('bytes') == len(raw) for p, raw in data.items())
        observations, calls = checks(data)
        result.update(observations)
        # Exercise the semantic source check directly, not merely the file digest.
        mutated = dict(data)
        mutated[FORMAL] = data[FORMAL].replace(b'0xfffffce7', b'0xfffffce6', 1)
        result['direct_source_mutation_rejected'] = mutated[FORMAL] != data[FORMAL] and not checks(mutated)[0]['formal_exact_body']
    except Exception as exc:
        error = type(exc).__name__ + ': ' + str(exc)
    finally:
        after = snapshot()
    pinned = all(actual.get(p, {}).get('sha256') == digest for p, digest in PINS.items())
    print(json.dumps({'passed': False, 'checks': result, 'local_guard_semantics': False, 'call_sites': calls, 'pinned': pinned, 'unchanged': before == actual == after, 'before': before, 'actual': actual, 'after': after, 'error': error}, sort_keys=True))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
