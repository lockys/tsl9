#!/usr/bin/env python3
import sys
if not sys.flags.isolated:
    sys.stderr.write('requires Python -I\n')
    raise SystemExit(1)
sys.dont_write_bytecode = True
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORMAL = 'src/native/receive/control_gates.c'
ORIGIN = 'experiments/tsl9-control-gates/src/control_gates.v1.c'
CANDIDATE = 'experiments/v4160-81ee-pure-c-candidate-turn73/leaf.c'
MANIFEST = 'src/source-manifest.json'
BUILD = 'src/source-build-manifest.json'
GUARD = 'scripts/verify-curated-source.py'
PINS = {
    FORMAL: '9eea3fd95c0bc7c0972a805cfa6473cba39a59c31bf33c50aece8413c96dfbe7',
    ORIGIN: '9eea3fd95c0bc7c0972a805cfa6473cba39a59c31bf33c50aece8413c96dfbe7',
    CANDIDATE: 'cef5564c6c10b95d5bac70e7400f62863776150d5e20c85af43b8c0a2545e0f4',
    MANIFEST: '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    BUILD: '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    GUARD: '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
}
NAME = b'tsl9_control_gates_provider_81ee'
SPAN = (b'REGION void tsl9_control_gates_provider_81ee(void)\n{\n'
        b'    REGS;\n'
        b'    PORT(".option push\\n.option norvc\\nauipc a0, 0x20004\\n.option pop\\n");\n'
        b'    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0xfffffce7)); LIVE;\n'
        b'    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");\n'
        b'    __builtin_unreachable();\n}')
DECL = b'REGION void tsl9_control_gates_provider_81ee(void);'
GUARD_LITERAL = (b"     for item in manifest['files']:\n"
                 b"         origin, dest = ROOT / item['origin'], ROOT / item['destination']\n"
                 b"         need(origin.resolve().is_relative_to(ROOT / 'experiments') and dest.resolve().is_relative_to(ROOT / 'src'), 'Bounded source paths')\n"
                 b"         need(sha(origin) == item['origin_sha256'] and sha(dest) == item['sha256'], 'Source hash: ' + item['destination'])\n"
                 b"         expected = origin.read_text(encoding='utf-8').replace('\\r\\n', '\\n').rstrip() + '\\n'\n"
                 b"         for old, new in item['replacements']:\n"
                 b"             need(expected.count(old) == 1, 'Unique recorded source adaptation')\n"
                 b"             expected = expected.replace(old, new)\n"
                 b"         need(dest.read_bytes() == expected.encode('utf-8'), 'Exact recorded adaptations: ' + item['destination'])\n")
LEAF = (b'extern volatile unsigned char tsl9_81ee_byte;\n\n' 
        b'unsigned int tsl9_81ee(void)\n{\n    return tsl9_81ee_byte;\n}\n')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def snapshot():
    out = {}
    for path in PINS:
        try:
            raw = (ROOT / path).read_bytes()
            out[path] = {'bytes': len(raw), 'sha256': digest(raw)}
        except OSError as exc:
            out[path] = {'error': type(exc).__name__}
    return out


def split(source):
    # Entire source pin closes every unrecognised alias, shadow, splice, directive,
    # and macro change; this is not a general C parser or preprocessor.
    if digest(source) != PINS[FORMAL] or source.count(SPAN) != 1:
        raise ValueError('unrecognised source or non-unique definition')
    start = source.index(SPAN)
    end = start + len(SPAN)
    result = source[:start] + DECL + source[end:]
    if result[:start] != source[:start] or result[start + len(DECL):] != source[end:]:
        raise ValueError('outside-span bytes changed')
    return result, start, end


def guard_expected(origin, replacements):
    expected = origin.decode('utf-8').replace('\r\n', '\n').rstrip() + '\n'
    for old, new in replacements:
        if expected.count(old) != 1:
            raise ValueError('non-unique manifest replacement')
        expected = expected.replace(old, new)
    return expected.encode('utf-8')


def main():
    before = snapshot()
    actual = snapshot()
    checks = {}
    details = {}
    error = None
    try:
        if len(sys.argv) != 1:
            raise ValueError('unexpected arguments')
        data = {p: (ROOT / p).read_bytes() for p in PINS}
        checks['actual_reads_match_snapshot'] = all(actual[p].get('sha256') == digest(v) and actual[p].get('bytes') == len(v) for p, v in data.items())
        checks['all_inputs_pinned'] = all(digest(data[p]) == pin for p, pin in PINS.items())
        if not all(checks.values()):
            raise ValueError('input changed or unrecognised')
        source = data[FORMAL]
        proposed, start, end = split(source)
        manifest = json.loads(data[MANIFEST])
        files = [x for x in manifest['files'] if x['destination'] == FORMAL]
        units = [x for x in manifest['native_units'] if x['name'] == 'control-gates']
        build = json.loads(data[BUILD])
        if len(files) != 1 or len(units) != 1:
            raise ValueError('ambiguous manifest mapping')
        item = files[0]
        expected = guard_expected(data[ORIGIN], item['replacements'])
        checks['mapping'] = item['origin'] == ORIGIN and units[0]['origin_unit'] == ORIGIN and units[0]['curated_unit'] == FORMAL and sum(u.get('name') == 'control-gates' and u.get('curated_unit') == FORMAL for u in build['native_units']) == 1
        checks['pinned_guard_literal'] = data[GUARD].count(b'\n'.join(line[1:] for line in GUARD_LITERAL.split(b'\n')[:-1]) + b'\n') == 1
        checks['actual_manifest_hashes'] = digest(data[ORIGIN]) == item['origin_sha256'] and digest(source) == item['sha256']
        checks['actual_guard_adaptation'] = source == expected
        checks['proposed_guard_mismatch'] = proposed != expected
        checks['proposed_hash_mismatch'] = digest(proposed) != item['sha256']
        checks['span_and_full_unchanged_outside'] = source.count(SPAN) == 1 and proposed[:start] == source[:start] and proposed[start + len(DECL):] == source[end:]
        checks['candidate_exact_and_incompatible_declaration'] = data[CANDIDATE] == LEAF and b'unsigned int tsl9_81ee(void)' in LEAF and DECL.startswith(b'REGION void ')
        mutated = source.replace(b'0xfffffce7', b'0xfffffce6', 1)
        checks['negative_direct_guard'] = mutated != source and mutated != expected
        checks['negative_direct_hash'] = digest(mutated) != item['sha256']
        try:
            split(mutated)
        except ValueError:
            checks['negative_split_rejected'] = True
        else:
            checks['negative_split_rejected'] = False
        details = {'span_start': start, 'span_end_exclusive': end, 'declaration': DECL.decode(), 'proposed_sha256': digest(proposed), 'candidate_status': 'contract only; different symbol and incompatible C return type; no bridge or ABI equivalence asserted'}
    except Exception as exc:
        error = type(exc).__name__ + ': ' + str(exc)
    finally:
        after = snapshot()
    local = error is None and bool(checks) and all(checks.values()) and before == actual == after
    print(json.dumps({'passed': False, 'local_checks': local, 'checks': checks, 'details': details, 'before': before, 'actual': actual, 'after': after, 'unchanged': before == actual == after, 'error': error}, sort_keys=True))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
