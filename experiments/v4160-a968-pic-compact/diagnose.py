#!/usr/bin/env python3
"""Offline fail-closed prerequisite diagnostic; no input modification or linking."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / 'experiments/v4160-a968-pic-aggregate'
AUDIT = HERE / 'audit.py'
PARSER = HERE / 'run-01/tree/src/native/tx_candidate/postpass/elf32.py'
# Local change-detection pins, not externally authenticated trust anchors.
PINS = {AUDIT: '5330bc897262e2905f7d32d35597a44caf236b6f407db416ecb2c2711c409a90',
        PARSER: '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_dependencies():
    # Read and verify both before executing either; execute those exact bytes.
    sources = {p: p.read_bytes() for p in PINS}
    for p, expected in PINS.items():
        if sha(sources[p]) != expected:
            raise ValueError('local dependency pin mismatch: ' + str(p))
    parser = {'__name__': '_pinned_elf32', '__file__': str(PARSER)}
    exec(compile(sources[PARSER], str(PARSER), 'exec'), parser)
    # Avoid audit.py re-reading the parser after authentication.
    original = b"ELF = runpy.run_path(str(RUN / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']"
    if sources[AUDIT].count(original) != 1:
        raise ValueError('unexpected audit loader')
    expected = b"expected_rel = [(0, 23, 'state_byte', 'UND', 0, 0), (4, 24, '.Lpcrel_hi0', SEC, 0, 0)]"
    tagged = b"expected_rel = [(0, 23, 'state_byte', ('special', 'UND'), 0, 0), (4, 24, '.Lpcrel_hi0', ('section', SEC), 0, 0)]"
    if sources[AUDIT].count(expected) != 1:
        raise ValueError('unexpected audit relocation expectation')
    source = sources[AUDIT].replace(original, b'# ELF supplied from verified bytes').replace(expected, tagged)
    audit = {'__name__': '_pinned_audit', '__file__': str(AUDIT), 'ELF': parser['ELF']}
    exec(compile(source, str(AUDIT), 'exec'), audit)
    # Keep the inherited leaf-owner check intact, but tag every relocation target.
    def relocs(e, name):
        return sorted((r['offset'], r['type'], r['symbol']['name'],
                       section_identity(e, r['symbol']['index']), r['symbol']['value'], r['addend'])
                      for r in e.relocations if r['owner'] == name)
    audit['relocs'] = relocs
    return audit


def validate_sections(e):
    # The inherited audit addresses relocation owners by name, including non-alloc
    # and empty sections. Reject any ambiguity rather than silently alias them.
    if len(e.sections) >= 0xff00:
        raise ValueError('extended section numbering unsupported')
    names = [s['name'] for s in e.sections]
    if len(names) != len(set(names)):
        raise ValueError('duplicate section name')
    for s in e.symbols:
        section_identity(e, s['index'])


def section_identity(e, i):
    if i == 0:
        return ('special', 'UND')
    if i >= 0xff00:
        if i == 0xfff1:
            return ('special', 'ABS')
        if i == 0xfff2:
            return ('special', 'COMMON')
        if i == 0xffff:
            raise ValueError('SHN_XINDEX unsupported')
        raise ValueError('unsupported reserved section index: %#x' % i)
    if i >= len(e.sections):
        raise ValueError('invalid section index: %#x' % i)
    return ('section', e.sections[i]['name'])


def symbols(e):
    return Counter((s['name'], s['value'], s['size'], s['info'], s['other'],
                    section_identity(e, s['index'])) for s in e.symbols)


def differences(x, y):
    return [{'symbol': list(k), 'count': n} for k, n in sorted((x-y).items())]


def diagnose():
    a = load_dependencies()
    mapping_sha = sha((ROOT / 'src/compact-layout.json').read_bytes())
    if mapping_sha != 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b':
        raise ValueError('mapping SHA-256 mismatch')
    results = {}
    for mode in ('c', 'cpp'):
        name = 'NOT-FLASHABLE-candidate-aliases-' + mode + '.o'
        old = a['ELF'](a['BASE'] / name)
        new = a['ELF'](a['RUN'] / 'aggregate' / name)
        validate_sections(old)
        validate_sections(new)
        errors, section_diffs = a['check'](old, new)
        old_sha, new_sha = sha(old.raw), sha(new.raw)
        if old_sha != a['PINS'][mode]:
            raise ValueError('baseline SHA-256 mismatch: ' + mode)
        mutations = a['mutations'](old, new)
        if not all(x['passed'] for x in mutations):
            errors.append('section audit mutation failed')
        before, after = symbols(old), symbols(new)
        results[mode] = {'baseline_sha256': old_sha, 'aggregate_sha256': new_sha,
                         'alloc_audit_errors': errors, 'alloc_differences': section_diffs,
                         'mutations_passed': all(x['passed'] for x in mutations),
                         'symbols_removed': differences(before, after), 'symbols_added': differences(after, before)}
    return {'passed': False, 'status': 'incomplete',
            'blocker': 'complete metadata/section/relocation audit and exact symbol allowlist not established',
            'copied_tree_metadata_guard': {'status': 'not_run', 'reason': 'unverified executable dependencies'},
            'mapping_sha256': mapping_sha,
            'mapping_matches_original_pin': mapping_sha == 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b',
            'modes': results}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def self_test():
    import copy
    import tempfile
    from unittest.mock import patch
    a = load_dependencies()
    path = a['BASE'] / 'NOT-FLASHABLE-candidate-aliases-c.o'
    e = a['ELF'](path)
    validate_sections(e)
    require(len({section_identity(e, i) for i in (0, 0xfff1, 0xfff2)}) == 3,
            'special section identities are not distinct')
    for i in (0xffff, 0xff00, len(e.sections)):
        try:
            section_identity(e, i)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid index accepted')
    for size, flags in ((1, 2), (0, 2), (1, 0), (0, 0)):
        changed = copy.deepcopy(e)
        duplicate = copy.deepcopy(changed.sections[1])
        duplicate.update(size=size, flags=flags)
        changed.sections.append(duplicate)
        try:
            validate_sections(changed)
        except ValueError:
            pass
        else:
            raise AssertionError('duplicate accepted')
    # Same alloc owner and relocation, only the target changes from SHN_UNDEF
    # to a real section literally named UND. This must fail the inherited check.
    old = copy.deepcopy(e)
    new = copy.deepcopy(e)
    for obj in (old, new):
        ordinary = copy.deepcopy(obj.sections[1])
        ordinary.update(name='UND', flags=0, size=0)
        obj.sections.append(ordinary)
        r = next(r for r in obj.relocations if r['owner'] != a['SEC'] and
                 r['owner'] in a['sections'](obj) and r['symbol']['name'] != a['LEAF'])
        r['symbol'] = dict(r['symbol'], index=0)
    r = next(r for r in new.relocations if r['owner'] != a['SEC'] and
             r['owner'] in a['sections'](new) and r['symbol']['name'] != a['LEAF'])
    r['symbol']['index'] = len(new.sections) - 1
    validate_sections(old)
    validate_sections(new)
    errors, _ = a['check'](old, new)
    require('unexpected section difference: ' + r['owner'] in errors,
            'UND section relocation change not detected')
    with tempfile.TemporaryDirectory() as tmp:
        truncated = Path(tmp) / 'truncated.o'
        truncated.write_bytes(e.raw[:50])
        try:
            a['ELF'](truncated)
        except Exception:
            pass
        else:
            raise AssertionError('truncated ELF accepted')
        # Alter each real dependency independently and observe every exec call.
        read_bytes = Path.read_bytes
        for target in (AUDIT, PARSER):
            def altered_read(path):
                raw = read_bytes(path)
                return raw + b'\n# changed' if path == target else raw

            with patch.object(Path, 'read_bytes', altered_read), patch('builtins.exec') as execute:
                try:
                    load_dependencies()
                except ValueError as exc:
                    require(str(exc) == 'local dependency pin mismatch: ' + str(target),
                            'unexpected rejection for ' + str(target))
                else:
                    raise AssertionError('changed dependency accepted: ' + str(target))
                require(not execute.called, 'exec occurred before rejecting ' + str(target))
        changed_input = Path(tmp) / 'changed.o'
        changed_input.write_bytes(e.raw + b'changed')
        changed = a['ELF'](changed_input)
        require(sha(changed.raw) != sha(e.raw), 'changed input digest unchanged')
        changed_input.write_bytes(e.raw)
        require(sha(changed.raw) != sha(changed_input.read_bytes()), 'parsed raw did not retain input bytes')
    require(diagnose()['status'] == 'incomplete', 'diagnosis unexpectedly complete')
    return {'passed': True, 'status': 'self_test_passed'}


def main():
    try:
        if sys.argv[1:] == ['--self-test']:
            result, code = self_test(), 0
        elif sys.argv[1:]:
            raise ValueError('usage: diagnose.py [--self-test]')
        else:
            result, code = diagnose(), 1
    except Exception as exc:
        result, code = {'passed': False, 'status': 'error',
                        'error': {'type': type(exc).__name__, 'message': str(exc)}}, 2
    print(json.dumps(result, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
