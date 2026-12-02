#!/usr/bin/env python3
"""Incomplete offline audit: never approves the eight-leaf build."""
import hashlib
import json
import math
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
GUARD = ROOT / 'experiments/v4160-seven-leaf-canonical-guard/guard.py'
SCOPED = ROOT / 'experiments/v4160-seven-leaf-scoped-delta/diagnose.py'
# Locally reviewed current sources, not historical provenance or eight-leaf pins.
PINS = {GUARD: 'e6fc5b6af0a735faf43124788be809777199a0070e7ca247464a0c24a22fcf3e',
        SCOPED: '2195eb59f2ce33468d2a4c6c5d9633162e7b3507726b0dd4d411ae0845ab56a1'}
CASES = {'unplaced-c', 'unplaced-cpp', 'aliases-c', 'aliases-cpp'}


def keys(value, expected, where):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise ValueError(where + ': unexpected keys or type')


def strict_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key: ' + key)
            result[key] = value
        return result
    def constant(value):
        raise ValueError('nonfinite JSON number: ' + value)
    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError('nonfinite JSON number: ' + value)
        return number
    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant, parse_float=finite_float)


def record(value, fields, where):
    keys(value, fields, where)
    for key, kind in fields.items():
        item = value[key]
        if kind == 'int':
            valid = type(item) is int and item >= 0
        elif kind == 'signed':
            valid = type(item) is int
        elif kind == 'addend':
            valid = item is None or type(item) is int
        elif kind == 'str':
            valid = isinstance(item, str)
        elif kind == 'nullable_str':
            valid = item is None or isinstance(item, str)
        elif kind == 'hex':
            valid = item is None or (isinstance(item, str) and re.fullmatch(r'(?:[0-9a-f]{2})*', item) is not None)
        else:
            raise ValueError(where + ': unsupported field schema')
        if not valid:
            raise ValueError(where + '.' + key + ': invalid ' + kind)


SYMBOL = dict.fromkeys(('value', 'size', 'type', 'binding', 'visibility', 'other'), 'int')
SYMBOL.update(name='str', owner='nullable_str')
HEADER = dict.fromkeys(('index', 'name_offset', 'type', 'flags', 'address', 'offset', 'size',
                        'link', 'info', 'alignment', 'entry_size'), 'int')
HEADER['name'] = 'str'
SECTION = {k: HEADER[k] for k in ('name', 'type', 'flags', 'address', 'size', 'alignment', 'entry_size', 'info')}
SECTION.update(link='nullable_str', bytes_hex='hex')


def symbol(value, where, inventory=False):
    fields = dict(SYMBOL)
    if inventory:
        fields['section_index'] = 'int'
    else:
        fields['table'] = 'str'
        if isinstance(value, dict) and 'special_index' in value:
            fields['special_index'] = 'int'
    record(value, fields, where)
    if not inventory and ((value['owner'] is None) != ('special_index' in value)):
        raise ValueError(where + ': invalid symbol owner')


def section_bytes(value, section_type, size, where):
    if (value is None) != (section_type == 8) or (value is not None and len(value) != 2 * size):
        raise ValueError(where + ': invalid section bytes')


def excluded_record(value, kind, where):
    if kind in ('sections', 'relocation_sections'):
        keys(value, {'header', 'bytes_hex'}, where)
        record(value['header'], HEADER, where + '.header')
        record({'bytes_hex': value['bytes_hex']}, {'bytes_hex': 'hex'}, where)
        if kind == 'relocation_sections' and value['header']['type'] not in (4, 9):
            raise ValueError(where + ': invalid relocation section type')
        section_bytes(value['bytes_hex'], value['header']['type'], value['header']['size'], where)
    else:
        fields = dict.fromkeys(('relocation_section_index', 'owner_index', 'offset', 'type'), 'int')
        fields.update(relocation_section='str', owner='str', addend='addend', symbol='nested')
        keys(value, fields, where)
        symbol(value['symbol'], where + '.symbol', inventory=True)
        record({k: value[k] for k in fields if k != 'symbol'},
               {k: v for k, v in fields.items() if k != 'symbol'}, where)


def delta_record(value, field, where):
    if field == 'global_function_symbols':
        symbol(value, where)
    elif field == 'nonleaf_alloc':
        record(value, SECTION, where)
        section_bytes(value['bytes_hex'], value['type'], value['size'], where)
    elif field == 'nonleaf_relocations':
        keys(value, {'owner', 'offset', 'type', 'addend', 'target', 'relocation_section'}, where)
        record({k: value[k] for k in ('owner', 'offset', 'type', 'addend')},
               {'owner': 'str', 'offset': 'int', 'type': 'int', 'addend': 'addend'}, where)
        symbol(value['target'], where + '.target')
        record(value['relocation_section'], {'name': 'str', 'type': 'int', 'link': 'int', 'info': 'int'}, where + '.relocation_section')
        if value['relocation_section']['type'] not in (4, 9):
            raise ValueError(where + '.relocation_section: invalid relocation section type')
    else:
        raise ValueError(where + ': unsupported delta')


def validate(parsed):
    keys(parsed, {'status', 'python_optimize', 'cases'}, 'report')
    if parsed['status'] != 'INCOMPLETE-NOT-APPROVED':
        raise ValueError('unexpected guard status')
    if type(parsed['python_optimize']) is not int or parsed['python_optimize'] != sys.flags.optimize:
        raise ValueError('guard optimization mode mismatch')
    keys(parsed['cases'], CASES, 'cases')
    result = {}
    for name, case in parsed['cases'].items():
        keys(case, {'ambiguities_fail_closed', 'excluded_leaf_not_approved', 'flags',
                    'global_function_symbols', 'nonleaf_alloc', 'nonleaf_relocations'}, name)
        ambiguity = case['ambiguities_fail_closed']
        keys(ambiguity, {'six', 'seven'}, name + '.ambiguities')
        if any(not isinstance(ambiguity[k], list) or any(not isinstance(x, str) or not x for x in ambiguity[k]) for k in ambiguity):
            raise ValueError(name + ': invalid ambiguities')
        excluded = case['excluded_leaf_not_approved']
        keys(excluded, {'six', 'seven'}, name + '.excluded')
        for side in excluded:
            keys(excluded[side], {'sections', 'relocations', 'relocation_sections'}, name + '.excluded.' + side)
            for kind, values in excluded[side].items():
                where = name + '.excluded.' + side + '.' + kind
                if not isinstance(values, list):
                    raise ValueError(where + ': invalid excluded leaf')
                for item in values:
                    excluded_record(item, kind, where)
        if not isinstance(case['flags'], list) or len(case['flags']) != 2 or any(type(x) is not int or x < 0 for x in case['flags']):
            raise ValueError(name + ': invalid flags')
        for field in ('global_function_symbols', 'nonleaf_alloc', 'nonleaf_relocations'):
            delta = case[field]
            keys(delta, {'equal', 'six_count', 'seven_count', 'six_only', 'seven_only'}, name + '.' + field)
            if type(delta['equal']) is not bool or any(type(delta[k]) is not int or delta[k] < 0 for k in ('six_count', 'seven_count')) or any(not isinstance(delta[k], list) for k in ('six_only', 'seven_only')):
                raise ValueError(name + '.' + field + ': invalid delta')
            identities = set()
            for side in ('six_only', 'seven_only'):
                for item in delta[side]:
                    where = name + '.' + field + '.' + side
                    keys(item, {'count', 'record'}, where)
                    if type(item['count']) is not int or item['count'] <= 0:
                        raise ValueError(where + ': invalid count')
                    delta_record(item['record'], field, where + '.record')
                    identity = json.dumps(item['record'], sort_keys=True, separators=(',', ':'))
                    if identity in identities:
                        raise ValueError(name + '.' + field + ': duplicate delta record')
                    identities.add(identity)
            six_only = sum(item['count'] for item in delta['six_only'])
            seven_only = sum(item['count'] for item in delta['seven_only'])
            six_shared = delta['six_count'] - six_only
            seven_shared = delta['seven_count'] - seven_only
            if (six_shared < 0 or seven_shared < 0 or six_shared != seven_shared
                    or delta['equal'] != (six_only == 0 and seven_only == 0)):
                raise ValueError(name + '.' + field + ': inconsistent delta')
        result[name] = {'ambiguities_fail_closed': ambiguity,
                        'nonleaf_alloc_equal': case['nonleaf_alloc']['equal'],
                        'nonleaf_relocations_equal': case['nonleaf_relocations']['equal']}
    return result


def audit():
    report = {'passed': False, 'python_optimize': sys.flags.optimize,
              'seven_leaf_canonical_diagnostic': None,
              'unimplemented': [
                  'pre-established independent pins for all four eight-leaf ELF inputs',
                  '10408 section bytes, symbol, relocation and undefined witness identity',
                  '139aa caller relocation and JAL site identity',
                  'all other seven-leaf guards',
                  'seven/eight selected section comparison including nonleaf exact bytes',
                  'real ELF mutation tests with exact rejection reasons',
                  'source and compilation flag provenance']}
    try:
        sources = {}
        for path, pin in PINS.items():
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != pin:
                raise ValueError('source pin mismatch: ' + str(path.relative_to(ROOT)))
            sources[path] = raw
        # Execute exactly the checked bytes, not a later re-read of guard.py.
        bootstrap = "import sys; p=sys.argv[1]; exec(compile(sys.stdin.buffer.read(), p, 'exec'), {'__file__': p, '__name__': '__main__'})"
        cmd = [sys.executable] + ['-O'] * sys.flags.optimize + ['-B', '-c', bootstrap, str(GUARD)]
        proc = subprocess.run(cmd, cwd=ROOT, input=sources[GUARD], capture_output=True, check=False)
        if proc.returncode != 1:
            raise ValueError('unexpected guard exit code: ' + str(proc.returncode))
        parsed = strict_json(proc.stdout.decode('utf-8'))
        cases = validate(parsed)
        report['seven_leaf_canonical_diagnostic'] = {'result': 'incomplete', 'exit_code': 1,
            'status': parsed['status'], 'python_optimize': parsed['python_optimize'], 'cases': cases}
    except Exception as exc:
        report['seven_leaf_canonical_diagnostic'] = {'result': 'invalid', 'error': type(exc).__name__ + ': ' + str(exc)}
    return report


def main():
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
