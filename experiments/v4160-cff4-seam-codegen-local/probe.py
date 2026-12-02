#!/usr/bin/env python3
"""Offline, fail-closed ELF observation; never executes target code."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
TOOLS = r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
PINS = {
    'experiments/v4160-cff4-seam-codegen-local/candidate.c': '88232f610e6b701d3c9274a882b54cf07386224ff7170affd60ced61eca6ba23',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    'experiments/v4160-bf13-backed-release/elf.py': '6d42c704af3a9553aa6a632b8a6923c62c861315ee54cdcb894c7949a90c7818',
    'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
HASHES = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
          'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
REFERENCE = bytes.fromhex('03457400efd04f8103457400')


def bounded_read(path, limit):
    with path.open('rb') as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError('file size limit exceeded: ' + str(path))
    return data


def checked(path, digest, limit=2000000):
    data = bounded_read(path, limit)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('hash mismatch: ' + str(path))
    return data


def decode_reference_jal(raw, pc):
    if len(raw) != 4:
        raise ValueError('reference JAL length')
    word = int.from_bytes(raw, 'little')
    if word & 0x7f != 0x6f or (word >> 7) & 31 != 1:
        raise ValueError('reference JAL opcode or destination')
    immediate = ((word >> 31) << 20) | (((word >> 12) & 0xff) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 0x3ff) << 1)
    if immediate & (1 << 20):
        immediate -= 1 << 21
    return (pc + immediate) & 0xffffffff


def validate_reference_call(raw):
    if decode_reference_jal(raw, 0xcff8) != 0xa00c:
        raise ValueError('reference call target mismatch')


def anchor(image):
    if len(image) != 76800 or image[0xcff4-0x8000:0xd000-0x8000] != REFERENCE:
        raise ValueError('reference anchor mismatch')
    validate_reference_call(image[0xcff8-0x8000:0xcffc-0x8000])


def validate_linked_seam(seam, provider, sec):
    if (seam['info'] & 15 != 2 or seam['value'] != 0xcff4 or provider['value'] != 0xa00c
            or sec['type'] != 1 or sec['flags'] & 6 != 6 or sec['flags'] & 0x800):
        raise ValueError('link address or section mismatch')
    off = seam['value'] - sec['address']
    if off < 0 or seam['size'] == 0 or off + seam['size'] > sec['size']:
        raise ValueError('symbol extent mismatch')
    return off


def call_offset(rels, object_seam, code):
    if len(rels) != 1 or rels[0]['section'] != object_seam['section'] or rels[0]['symbol'] != 'provider' or rels[0]['type'] != 19 or rels[0]['addend'] != 0:
        raise ValueError('expected one zero-addend provider CALL_PLT relocation in seam section')
    offset = rels[0]['offset'] - object_seam['value']
    if offset < 0 or offset + 8 > object_seam['size'] or offset + 8 > len(code):
        raise ValueError('call outside function')
    return offset


def validate_layout(object_code, linked_code, offset):
    if (len(object_code) != len(linked_code) or offset < 0 or offset + 8 > len(object_code)
            or object_code[:offset] != linked_code[:offset]
            or object_code[offset + 8:] != linked_code[offset + 8:]):
        raise ValueError('object/linked seam layout mismatch')
    for start, mask in ((offset, 0xfff), (offset + 4, 0xfffff)):
        original = int.from_bytes(object_code[start:start + 4], 'little')
        linked = int.from_bytes(linked_code[start:start + 4], 'little')
        if (original & mask) != (linked & mask):
            raise ValueError('object/linked call non-immediate mismatch')


def main():
    result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'checks_completed': False}
    try:
        inputs = {k: checked(ROOT / k, v) for k, v in PINS.items()}
        image = inputs[next(k for k in PINS if k.endswith('.bin'))]
        anchor(image)
        tools = Path(os.environ.get('TSL9_NDK_BIN', TOOLS)).resolve()
        for name, digest in HASHES.items():
            checked(tools / name, digest, 200000000)
        reader = types.ModuleType('pinned_reader')
        exec(compile(inputs['experiments/v4160-bf13-backed-release/elf.py'], 'pinned elf.py', 'exec'), reader.__dict__)
        flags = json.loads(inputs['src/source-build-manifest.json'])['code_profiles']['queue-consumer-a0-a5']['c']
        if not isinstance(flags, list) or not all(isinstance(x, str) for x in flags):
            raise ValueError('invalid profile')
        removed = [x for x in flags if x.startswith('-ffixed-x')]
        if len(removed) != 25:
            raise ValueError('unexpected fixed-register profile')
        flags = [x for x in flags if x not in removed]
        env = {k: os.environ[k] for k in ('SystemRoot', 'TEMP', 'TMP') if k in os.environ}
        env['PATH'] = str(tools)
        with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as temp:
            d = Path(temp)
            obj, elfpath = d / 'candidate.o', d / 'candidate.elf'
            source = d / 'candidate.c'
            source.write_bytes(inputs['experiments/v4160-cff4-seam-codegen-local/candidate.c'])
            cmds = []
            result['commands'] = cmds
            def run(args):
                record = {'argv': [str(a).replace(str(d), '<work>') for a in args]}
                cmds.append(record)
                try:
                    p = subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60, env=env, cwd=d)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    record['error'] = str(exc)
                    raise
                record.update({'exit': p.returncode, 'stderr': p.stderr.strip()})
                return p.returncode
            if run([tools / 'clang.exe', '--no-default-config', *flags, '-c', source, '-o', obj]):
                raise ValueError('compile failed')
            objelf = reader.ELF(bounded_read(obj, 2000000))
            if objelf.header[0] != 1:
                raise ValueError('expected ET_REL')
            object_seams = [s for s in objelf.symbols if s['name'] == 'seam']
            if len(object_seams) != 1:
                raise ValueError('missing/ambiguous object seam')
            object_seam = object_seams[0]
            if not 0 < object_seam['section'] < len(objelf.sections):
                raise ValueError('invalid object seam section')
            object_sec = objelf.sections[object_seam['section']]
            if (object_sec['type'] != 1 or object_sec['flags'] & 6 != 6 or object_sec['flags'] & 0x800
                    or object_seam['info'] & 15 != 2 or object_seam['size'] == 0
                    or object_seam['value'] + object_seam['size'] > object_sec['size']):
                raise ValueError('object seam metadata or extent mismatch')
            rels = [{'section': r['section'], 'offset': r['offset'], 'type': r['type'], 'symbol': objelf.symbols[r['symbol']]['name'], 'addend': r['addend']} for r in objelf.relocations]
            base = [tools / 'ld.lld.exe', '-m', 'elf32lriscv', '--no-relax', '-e', 'seam', '--section-start=.text=0xcff4']
            missing_exit = run([*base, obj, '-o', d / 'missing.elf'])
            if missing_exit == 0 or 'undefined symbol: provider' not in cmds[-1]['stderr']:
                raise ValueError('missing-provider negative control failed')
            if run([*base, '--defsym=provider=0xa00c', obj, '-o', elfpath]):
                raise ValueError('link failed')
            linked = reader.ELF(bounded_read(elfpath, 2000000))
            if linked.header[0] != 2 or linked.relocations:
                raise ValueError('expected resolved ET_EXEC')
            symbols = {name: [s for s in linked.symbols if s['name'] == name] for name in ('seam', 'provider')}
            if any(len(v) != 1 for v in symbols.values()):
                raise ValueError('missing/ambiguous symbols')
            seam, provider = symbols['seam'][0], symbols['provider'][0]
            if not 0 < seam['section'] < len(linked.sections):
                raise ValueError('invalid linked seam section')
            sec = linked.sections[seam['section']]
            off = validate_linked_seam(seam, provider, sec)
            code = linked.data(sec)[off:off + seam['size']]
            # Decode only the observed AUIPC/JALR call pair, not arbitrary code.
            call_off = call_offset(rels, object_seam, code)
            object_code = objelf.data(object_sec)[object_seam['value']:object_seam['value'] + object_seam['size']]
            validate_layout(object_code, code, call_off)
            auipc = int.from_bytes(code[call_off:call_off+4], 'little')
            jalr = int.from_bytes(code[call_off+4:call_off+8], 'little')
            if auipc & 0xfff != 0x097 or jalr & 0xfffff != 0x080e7:
                raise ValueError('unexpected call encoding')
            hi = auipc & 0xfffff000
            if hi & 0x80000000:
                hi -= 0x100000000
            lo = jalr >> 20
            if lo & 0x800:
                lo -= 0x1000
            target = (seam['value'] + call_off + hi + lo) & 0xffffffff
            if target != 0xa00c:
                raise ValueError('decoded call target mismatch')
            changed = bytearray(image); changed[0xcff4-0x8000] ^= 1
            try:
                anchor(changed)
            except ValueError:
                pass
            else:
                raise ValueError('altered-reference negative control failed')
            if len(code) < len(REFERENCE):
                raise ValueError('candidate shorter than reference window')
            if code[:len(REFERENCE)] == REFERENCE:
                comparison = 'matching 12-byte window (not proof of ABI equivalence)'
            else:
                comparison = 'mismatch'
            observations = {'checks_completed': True, 'reference_address': '0xcff4..0xcfff', 'reference_hex': REFERENCE.hex(),
                'linked_address': hex(seam['value']), 'provider_address': hex(provider['value']), 'linked_size': len(code), 'linked_hex': code.hex(),
                'same_offset_differences': [{'address': hex(0xcff4+i), 'reference': f'{a:02x}', 'candidate': f'{b:02x}'} for i, (a, b) in enumerate(zip(REFERENCE, code)) if a != b],
                'comparison': comparison, 'candidate_sha256': PINS['experiments/v4160-cff4-seam-codegen-local/candidate.c'], 'object_relocations': rels, 'decoded_call_address': hex(seam['value'] + call_off),
                'decoded_call_target': hex(target), 'decoded_return_address': hex(seam['value'] + call_off + 8), 'removed_profile_flags': removed,
                'negative_controls': {'missing_provider': 'rejected', 'altered_reference_anchor': 'rejected'}, 'commands': cmds}
        result.update(observations)
    except Exception as exc:
        result['checks_completed'] = False
        result['error'] = f'{type(exc).__name__}: {exc}'
    print(json.dumps(result, indent=2))
    return 2


if __name__ == '__main__':
    sys.exit(main())
