#!/usr/bin/env python3
"""Offline ET_REL mapping observation; never approves or executes firmware."""
import collections
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import struct
import sys
import tempfile
import types

sys.dont_write_bytecode = True
PINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
HELPER_PIN = '2d2694fe76a4bf82c6e647b776fc47ffce17e4b064ad846bcd9ed5f9314dc529'
BASELINE_PINS = {
    'c/feature-state-records/unit.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
    'cpp/feature-state-records/unit.o': 'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
    'NOT-FLASHABLE-unplaced-c.o': '9583c6d3ce2e51117900db6bdf081add49e8d65c59e127933a70ad2c719013e8',
    'NOT-FLASHABLE-unplaced-cpp.o': '4cb54d0def34bb20c767b7c9db75c92fc49cf40e859e196163a54c8776be1c77',
    'NOT-FLASHABLE-candidate-aliases-c.o': '453c4af6fdd4956a7d3b0b982592881989649825c66d01800c08c4ff482cb388',
    'NOT-FLASHABLE-candidate-aliases-cpp.o': '402fa6b4aeb78667988b9ba7214c0cc9dcce65427ceac6120e805261b65431a3',
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate_output(value):
    """Reject untrusted path-bearing strings anywhere, including object keys."""
    if isinstance(value, str):
        # These fixed relative evidence labels and public URL are not local paths.
        labels = {'c/feature-state-records/unit.o', 'cpp/feature-state-records/unit.o'}
        if value in labels or value == 'offline unplaced ET_REL only; no device evidence':
            return
        value = value.replace('https://android.googlesource.com/toolchain/llvm-project', '')
        if re.fullmatch(r'<SPECIAL:[0-9a-f]{4}>', value):
            return
        need(re.fullmatch(r'[A-Za-z0-9_.$+<>=(),; -]*', value) is not None, 'unsafe output')
    elif isinstance(value, dict):
        for key, item in value.items():
            need(isinstance(key, str), 'unsafe output')
            validate_output(key)
            validate_output(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            validate_output(item)
    else:
        need(value is None or type(value) in (bool, int), 'unsafe output')


def inventory(elf):
    need(elf.kind == 1 and len(elf.symbol_tables) == 1, 'expected single-table ET_REL')
    rows = []
    for ordinal, sym in enumerate(elf.symbols):
        if not re.fullmatch(r'\$[xd](?:\.\d+)?', sym['name']):
            continue
        idx = sym['index']
        need(idx != 0xffff and (idx < len(elf.sections) or idx >= 0xff00), 'invalid section index')
        section = elf.sections[idx]['name'] if idx < len(elf.sections) else '<SPECIAL:%04x>' % idx
        rows.append(dict(ordinal=ordinal, name=sym['name'], section_index=idx, section=section,
                         value=sym['value'], size=sym['size'], info=sym['info'], other=sym['other']))
    counts = dict(sorted(collections.Counter(row['section'] for row in rows).items()))
    headers = [{k: s[k] for k in ('index', 'name', 'type', 'flags', 'size', 'link', 'info', 'alignment', 'entry_size')}
               for s in elf.sections if s['name'] in ('.comment', '.riscv.attributes')]
    return {'sha256': digest(elf.raw), 'mapping_count': len(rows), 'mapping_by_section': counts, 'mappings': rows, 'metadata_headers': headers}


def projection(rows):
    return collections.Counter((r['name'][:2], r['section'], r['value'], r['size'], r['info'], r['other']) for r in rows)


def differences(a, b):
    def encode(counter):
        return [{'row': list(row), 'count': n} for row, n in sorted(counter.items())]
    return {'left_only': encode(a-b), 'right_only': encode(b-a)}


def controls():
    base = [dict(name='$d.1', section='.comment', value=0, size=0, info=0, other=0),
            dict(name='$d.2', section='<SPECIAL:fff1>', value=0, size=0, info=0, other=0)]
    original = projection(base)
    variants = {'missing': base[:1], 'duplicate': base + base[:1], 'wrong_section': [dict(base[0], section='.riscv.attributes'), base[1]],
                'wrong_value': [dict(base[0], value=1), base[1]], 'wrong_kind': [dict(base[0], name='$x.1'), base[1]]}
    return {name: projection(rows) != original for name, rows in variants.items()}


def checked_baselines():
    for name, pin in BASELINE_PINS.items():
        path = BASELINE / name
        need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(BASELINE.resolve()), 'baseline unavailable')
        need(digest(path.read_bytes()) == pin, 'baseline pin')


def temp_parent():
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    protected = [ROOT.resolve(), TOOLS.resolve()]
    need(all(parent != p and parent not in p.parents and p not in parent.parents for p in protected)
         and parent != BASELINE.resolve() and BASELINE.resolve() not in parent.parents, 'unsafe temp')
    return parent


def main():
    global ROOT, TOOLS, HELPER, PARSER, BASELINE
    ROOT = Path(__file__).resolve().parents[2]
    localappdata = Path(os.environ['LOCALAPPDATA'])
    TOOLS = localappdata / 'Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
    HELPER = ROOT / 'experiments/v4160-105c4-addrsig-remap-next/probe.py'
    PARSER = ROOT / 'src/native/tx_candidate/postpass/elf32.py'
    BASELINE = localappdata / 'Temp/tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'
    need(all(controls().values()), 'negative controls not detected')
    need(digest(PARSER.read_bytes()) == '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141', 'parser pin')
    for name, pin in PINS.items():
        need(digest((TOOLS / name).read_bytes()) == pin, 'tool pin ' + name)
    helper_bytes = HELPER.read_bytes()
    need(digest(helper_bytes) == HELPER_PIN, 'helper pin')
    helper = types.ModuleType('helper')
    helper.__file__ = str(HELPER)
    exec(compile(helper_bytes, str(HELPER), 'exec'), helper.__dict__)
    data = helper.snapshot()
    need(data['owner'].count(helper.BLOCK) == 1, 'owner block')
    elf_spec = importlib.util.spec_from_file_location('elf32', PARSER)
    elf_module = importlib.util.module_from_spec(elf_spec)
    elf_spec.loader.exec_module(elf_module)
    profiles = json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    tempbase = temp_parent()
    need(BASELINE.is_dir(), 'baseline unavailable')
    checked_baselines()
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'scope': 'offline unplaced ET_REL only; no device evidence',
              'input_sha256': {key: digest(value) for key, value in data.items()}, 'tool_sha256': PINS,
              'helper_sha256': HELPER_PIN, 'baseline_sha256': BASELINE_PINS,
              'synthetic_negative_controls_detected': controls(), 'cases': {}}
    with tempfile.TemporaryDirectory(prefix='v4160-mapping-origin-', dir=tempbase) as temp:
        work = Path(temp)
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=temp, TMP=temp, TMPDIR=temp)
        def run(tool, args):
            proc = subprocess.run([str(TOOLS / tool), *map(str, args)], cwd=work, env=env, capture_output=True, timeout=120)
            need(proc.returncode == 0, 'tool failed: ' + tool)
            return proc.stdout.decode('utf-8', 'replace').splitlines()
        report['tool_versions'] = {name: run(name, ['--version'])[0] for name in PINS}
        for mode in ('c', 'cpp'):
            folder = work / mode
            folder.mkdir()
            flags = profiles[mode]
            case = {'compile_key_args': flags, 'link_key_args': ['-m', 'elf32lriscv', '-r', '--no-relax'], 'stages': {}}
            for name, source in (('owner', data['owner']), ('split', data['owner'].replace(helper.BLOCK, b'', 1)), ('leaf', data['leaf'])):
                directory = folder / name
                directory.mkdir()
                src = directory / ('leaf.c' if name == 'leaf' else 'feature_state_records.c')
                src.write_bytes(source)
                extra = ['-Dleaf=' + helper.NAME, '-nostdinc'] if name == 'leaf' else []
                run('clang.exe', [*flags, *extra, '-c', src, '-o', folder / (name + '.o')])
                need(src.read_bytes() == source, 'source changed')
                case['stages'][name] = inventory(elf_module.ELF(folder / (name + '.o')))
            case['leaf_extra_args'] = ['-Dleaf=' + helper.NAME, '-nostdinc']
            for name, inputs in (('owner_single', ['owner']), ('split_single', ['split']), ('leaf_single', ['leaf']), ('split_leaf', ['split', 'leaf']), ('leaf_split', ['leaf', 'split'])):
                out = folder / (name + '.o')
                run('ld.lld.exe', ['-m', 'elf32lriscv', '-r', '--no-relax', *[folder / (x + '.o') for x in inputs], '-o', out])
                case['stages'][name] = inventory(elf_module.ELF(out))
            # Change one symbol's st_name only in a temporary leaf copy; section bytes
            # and all other symbol fields remain untouched. This is not a candidate.
            case['object_negative_controls'] = {}
            leaf_path = folder / 'leaf.o'
            leaf_elf = elf_module.ELF(leaf_path)
            table = next(s for s in leaf_elf.sections if s['type'] == 2)
            for section in ('.comment', '.riscv.attributes'):
                matches = [r for r in case['stages']['leaf']['mappings'] if r['section'] == section and r['name'].startswith('$d')]
                need(len(matches) == 1, 'control symbol not unique')
                raw = bytearray(leaf_elf.raw)
                struct.pack_into('<I', raw, table['offset'] + matches[0]['ordinal'] * 16, 0)
                label = 'control_' + ('comment' if section == '.comment' else 'attributes')
                altered = folder / (label + '.o')
                altered.write_bytes(raw)
                before = inventory(elf_module.ELF(altered))
                out = folder / (label + '_linked.o')
                run('ld.lld.exe', ['-m', 'elf32lriscv', '-r', '--no-relax', altered, '-o', out])
                after = inventory(elf_module.ELF(out))
                expected = '.comment' if section == '.comment' else '<SPECIAL:fff1>'
                delta = differences(projection(case['stages']['leaf_single']['mappings']), projection(after['mappings']))
                need(delta == {'left_only': [{'row': ['$d', expected, 0, 0, 0, 0], 'count': 1}], 'right_only': []}, 'object control mismatch')
                case['object_negative_controls'][label] = {'input': before, 'linked': after, 'difference': delta}
            baseline_owner = BASELINE / mode / 'feature-state-records' / 'unit.o'
            need(baseline_owner.is_file() and not baseline_owner.is_symlink(), 'baseline owner unavailable')
            case['stages']['baseline_owner'] = inventory(elf_module.ELF(baseline_owner))
            for label, basename in (('baseline_aggregate', 'NOT-FLASHABLE-unplaced-'), ('baseline_alias', 'NOT-FLASHABLE-candidate-aliases-')):
                path = BASELINE / (basename + mode + '.o')
                need(path.is_file() and not path.is_symlink(), 'baseline aggregate unavailable')
                case['stages'][label] = inventory(elf_module.ELF(path))
            s = case['stages']
            case['comparisons'] = {
                'fresh_vs_baseline_owner': differences(projection(s['owner']['mappings']), projection(s['baseline_owner']['mappings'])),
                'single_owner_vs_split_leaf': differences(projection(s['owner_single']['mappings']), projection(s['split_leaf']['mappings'])),
                'link_order': differences(projection(s['split_leaf']['mappings']), projection(s['leaf_split']['mappings']))}
            report['cases'][mode] = case
        need(helper.snapshot() == data, 'pinned inputs changed')
        checked_baselines()
    report['status'] = 'OBSERVED_NOT_APPROVAL'
    return report


def emit():
    try:
        report = main()
        validate_output(report)
        print(json.dumps(report, indent=2))
    except Exception as exc:
        allowed = {'parser pin', 'helper pin', 'baseline unavailable', 'baseline pin', 'unsafe temp',
                   'pinned inputs changed', 'source changed', 'owner block', 'negative controls not detected',
                   'control symbol not unique', 'object control mismatch'} | {'tool pin ' + x for x in PINS} | {'tool failed: ' + x for x in PINS}
        code = str(exc) if isinstance(exc, ValueError) and str(exc) in allowed else 'input_or_execution_error'
        print(json.dumps({'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'error': code}))


if __name__ == '__main__':
    emit()
    sys.exit(1)
