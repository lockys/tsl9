#!/usr/bin/env python3
"""Read-only section model; does not execute the formal verifier or target."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/verify-curated-source.py'
BASE = ROOT / 'build/curated-source/feature-state-records-20261025-v1/feature-state-records'
SCRIPT_PIN = '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832'
PINS = {'origin': 'f777d0ba792de8c8c20767a2940bd3d16ecf03bbe47da8b1c1cdc95841eb1f07',
        'curated': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a'}
TARGET = '.text.tsl9_feature_state_records_provider_105c4'
ERROR = 'Function code/allocation/relocations differ after source organization: feature-state-records/'


def need(value, message):
    if not value:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def static_guard(data):
    need(digest(data) == SCRIPT_PIN, 'verifier pin mismatch')
    tree = ast.parse(data)
    expected = ast.parse("need(pair[0] == pair[1], 'Function code/allocation/relocations differ after source organization: ' + unit['name'] + '/' + mode)").body[0]
    audit = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'audit']
    need(len(audit) == 1 and sum(ast.dump(n, include_attributes=False) == ast.dump(expected, include_attributes=False) for n in ast.walk(audit[0])) == 1, 'exact audit guard missing')
    expected_need = ast.parse('def need(value, message):\n    if not value:\n        raise ValueError(message)\n').body[0]
    need(sum(ast.dump(n, include_attributes=False) == ast.dump(expected_need, include_attributes=False) for n in tree.body) == 1, 'need guard changed')
    snippets = [
        "pair.append(facts(folder / 'unit.o', reader, unit['name']=='startup-data'))",
        "source = ROOT / unit['origin_unit' if variant == 'origin' else 'curated_unit']",
        "alloc = [dict(name=s['name'], bytes=s['size'], flags=s['flags'], type=s['type'], sha256=None if s['type']==8 else hashlib.sha256(elf.data(s)).hexdigest()) for s in elf.sections if s['flags'] & 2 and s['size']]",
    ]
    for snippet in snippets:
        node = ast.parse(snippet).body[0]
        need(sum(ast.dump(n, include_attributes=False) == ast.dump(node, include_attributes=False) for n in ast.walk(tree)) == 1, 'formal AST anchor missing')


def inventory(data):
    """Independent bounded ELF32 section parser; only nonempty SHF_ALLOC entries."""
    need(len(data) >= 52 and data[:7] == b'\x7fELF\x01\x01\x01', 'invalid ELF')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    need(h[1:4] == (1, 243, 1) and h[8] == 52 and h[11] == 40 and 0 < h[12] <= 4096 and 0 < h[13] < h[12], 'invalid ELF header')
    off, count = h[6], h[12]
    need(off >= 52 and off + count * 40 <= len(data), 'section table bounds')
    sections = [struct.unpack_from('<10I', data, off + i * 40) for i in range(count)]
    names = sections[h[13]]
    need(names[1] == 3 and names[5] <= 1048576 and names[4] + names[5] <= len(data), 'name table bounds')
    table = data[names[4]:names[4] + names[5]]
    need(table and table[0] == table[-1] == 0, 'invalid names')
    result = []
    seen = set()
    for s in sections:
        no, typ, flags, addr, pos, size, link, info, align, entsize = s
        need(no < len(table), 'name bounds')
        end = table.find(b'\0', no)
        need(end >= 0 and end - no <= 1024, 'name terminator')
        name = table[no:end].decode('ascii')
        if not flags & 2 or not size:
            continue
        need(name and name not in seen and typ in (1, 8), 'unsupported or duplicate section')
        seen.add(name)
        need(typ == 8 or pos + size <= len(data), 'section bounds')
        result.append({'name': name, 'bytes': size, 'flags': flags, 'type': typ,
                       'raw': None if typ == 8 else data[pos:pos + size]})
    need(result, 'empty allocated inventory')
    return result


def compare(origin, curated, mode):
    # Fixed miniature for the allocated_sections member only, not facts() in full.
    need(origin == curated, ERROR + mode)


def run():
    result = {'passed': False, 'model_checks_passed': False, 'modes': {}}
    try:
        source = SCRIPT.read_bytes()
        static_guard(source)
        snapshots = {}
        for mode in ('c', 'cpp'):
            sections = {}
            for variant in ('origin', 'curated'):
                path = BASE / mode / variant / 'unit.o'
                data = path.read_bytes()
                need(digest(data) == PINS[variant], 'object pin mismatch: ' + mode + '/' + variant)
                snapshots[path] = data
                sections[variant] = inventory(data)
            origin, curated = sections['origin'], sections['curated']
            compare(origin, curated, mode)
            matches = [s for s in curated if s['name'] == TARGET]
            need(len(matches) == 1 and matches[0]['raw'] == bytes.fromhex('034535007115133515008280'), 'target bytes mismatch')
            split = copy.deepcopy(curated)
            split.remove(next(s for s in split if s['name'] == TARGET))
            try:
                compare(origin, split, mode)
            except ValueError as exc:
                need(str(exc) == ERROR + mode, 'wrong model error')
            else:
                raise ValueError('missing section unexpectedly accepted')
            result['modes'][mode] = {'baseline_equal': True, 'target_missing_error': ERROR + mode,
                                      'section_count': len(origin), 'target_hex': matches[0]['raw'].hex()}
        need(SCRIPT.read_bytes() == source and all(p.read_bytes() == b for p, b in snapshots.items()), 'input changed')
        result['model_checks_passed'] = True
    except (OSError, ValueError, UnicodeError, struct.error, SyntaxError) as exc:
        result['modes'] = {}
        result['error'] = str(exc)
    return result


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
    sys.exit(1)
