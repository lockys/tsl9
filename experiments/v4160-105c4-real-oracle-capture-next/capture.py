#!/usr/bin/env python3
"""Capture one diagnostic original-owner object; never execute it."""
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / 'experiments/v4160-105c4-header-closure-local/run.py'
# Filled with the reviewed helper's exact digest; fail closed if it changes.
HELPER_SHA256 = '67e66d9d2ff5d63e0a7cdf65bae805771e81085cf0f3cfddd51554cef35bbe7a'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def load_helper():
    data = HELPER.read_bytes()
    need(digest(data) == HELPER_SHA256, 'closure helper pin mismatch')
    spec = importlib.util.spec_from_file_location('closure_helper', HELPER)
    module = importlib.util.module_from_spec(spec)
    # Execute the exact checked bytes, not a second potentially changed read.
    module.__file__ = str(HELPER)
    exec(compile(data, str(HELPER), 'exec'), module.__dict__)
    return module


def validate_object(data):
    """Independent narrow ELF sanity check, not a parser comparison."""
    need(len(data) >= 52 and data[:7] == b'\x7fELF\x01\x01\x01', 'not ELF32 little-endian')
    hdr = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    need(hdr[1:4] == (1, 243, 1) and hdr[8] == 52, 'not RISC-V ET_REL')
    shoff, entsize, count = hdr[6], hdr[11], hdr[12]
    need(entsize == 40 and count > 0 and shoff >= 52 and shoff + count * 40 <= len(data), 'invalid section table')
    sections = [struct.unpack_from('<10I', data, shoff + i * 40) for i in range(count)]
    matches = []
    for sec in sections:
        if sec[1] != 2:
            continue
        offset, size, link, entry = sec[4], sec[5], sec[6], sec[9]
        need(entry == 16 and size % 16 == 0 and offset + size <= len(data), 'invalid symbol table')
        need(0 < link < count and sections[link][1] == 3, 'invalid symbol strings')
        strings = sections[link]
        need(strings[4] + strings[5] <= len(data), 'invalid string table')
        names = data[strings[4]:strings[4] + strings[5]]
        for pos in range(offset, offset + size, 16):
            name, value, length, info, other, index = struct.unpack_from('<IIIBBH', data, pos)
            need(name < len(names), 'invalid symbol name')
            end = names.find(b'\0', name)
            need(end >= 0, 'unterminated symbol name')
            if names[name:end] == b'tsl9_feature_state_records_provider_105c4' and index != 0:
                matches.append((value, length, info, index))
    need(len(matches) == 1, 'target must have one definition')
    value, length, info, index = matches[0]
    need(0 < index < count and info == 0x12, 'invalid target symbol')
    section = sections[index]
    need(section[1] == 1 and section[2] & 0x6 == 0x6 and section[4] + section[5] <= len(data), 'invalid target section')
    need(length > 0 and value <= section[5] and length <= section[5] - value, 'target outside section')
    return {'section_index': index, 'section_offset': section[4], 'section_size': section[5],
            'symbol_value': value, 'symbol_size': length}


def capture():
    h = load_helper()
    need(os.name == 'nt', 'Windows host required')
    source_path = ROOT / 'src/native/receive/feature_state_records.c'
    manifest_path = ROOT / 'src/source-build-manifest.json'
    pins = {p: h.PINS[p] for p in (source_path, manifest_path, h.CLANG, h.HEADER)}
    h.check_pins(pins)
    source = source_path.read_bytes()
    manifest = manifest_path.read_bytes()
    need(digest(source) == h.PINS[source_path], 'source changed while reading')
    need(digest(manifest) == h.PINS[manifest_path], 'manifest changed while reading')
    profile = json.loads(manifest)['code_profiles']['queue-consumer-a0-a5']['c']
    need(type(profile) is list and all(type(x) is str for x in profile), 'invalid C profile')
    with tempfile.TemporaryDirectory(prefix='105c4 capture ') as tmp:
        cwd = Path(tmp)
        src, out, dep = (cwd / x for x in ('feature_state_records.c', 'owner.o', 'owner.d'))
        src.write_bytes(source)
        diagnostic = ['--no-default-config', '-nostdinc', '-isystem', h.RESOURCE.as_posix(), '-MD', '-MF', dep.as_posix()]
        argv = [h.CLANG.as_posix(), *profile, *diagnostic, '-c', src.as_posix(), '-o', out.as_posix()]
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        h.check_pins(pins)
        need(digest(src.read_bytes()) == digest(source), 'snapshot changed before compile')
        result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=90, shell=False)
        need(result.returncode == 0, 'compiler failed: ' + result.stderr.decode('utf-8', 'replace'))
        raw_dep = dep.read_bytes()
        dependencies = h.validate(raw_dep, cwd, out, [src, h.HEADER])
        obj = out.read_bytes()
        object_check = validate_object(obj)
        h.check_pins(pins)
        need(digest(src.read_bytes()) == digest(source), 'snapshot changed during compile')
        need(digest(HELPER.read_bytes()) == HELPER_SHA256, 'helper changed during capture')
        return {'status': 'CAPTURED_COMPARISON_UNFINISHED', 'object_base64': base64.b64encode(obj).decode(),
                'object_sha256': digest(obj), 'source_sha256': digest(source),
                'pins': {str(p): v for p, v in pins.items()}, 'helper_sha256': HELPER_SHA256,
                'object_check': object_check,
                'formal_c_profile': profile, 'diagnostic_flags': diagnostic, 'argv': argv,
                'cwd': str(cwd), 'environment': env, 'exit': result.returncode,
                'stdout_base64': base64.b64encode(result.stdout).decode(),
                'stderr_base64': base64.b64encode(result.stderr).decode(),
                'depfile_base64': base64.b64encode(raw_dep).decode(), 'dependencies': dependencies}


def main():
    try:
        report = capture()
    except Exception as exc:
        report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'error': type(exc).__name__ + ': ' + str(exc)}
    print(json.dumps(report, indent=2))
    return 0 if report['status'] == 'CAPTURED_COMPARISON_UNFINISHED' else 1


if __name__ == '__main__':
    sys.exit(main())
