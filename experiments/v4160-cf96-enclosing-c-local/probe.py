#!/usr/bin/env python3
"""Static compile/link and ELF inspection only; never runs generated code."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import types

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
TOOLS = Path(os.environ.get('TSL9_NDK_BIN', r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')).resolve()
PINS = {
    'experiments/v4160-cf96-enclosing-c-local/enclosing.c': 'be3966c94c080e6199e99f6bbf51756dcdd7faafda3baf1a78a7da622a12a5dc',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    'experiments/v4160-bf13-backed-release/elf.py': '6d42c704af3a9553aa6a632b8a6923c62c861315ee54cdcb894c7949a90c7818',
    'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
HASHES = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
TARGETS = {'p_e220': 0xe220, 'p_cc54': 0xcc54, 'p_bce0': 0xbce0, 'p_13c4e': 0x13c4e, 'p_a00c': 0xa00c, 'p_f9ec': 0xf9ec}
REF = bytes.fromhex('03457400efd04f8103457400')


def check(data, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('hash mismatch')
    return data


def reference(image):
    if len(image) != 76800 or image[0xcff4-0x8000:0xd000-0x8000] != REF:
        raise ValueError('reference anchor mismatch')
    w = int.from_bytes(REF[4:8], 'little')
    if w & 0xfff != 0x0ef:
        raise ValueError('reference JAL opcode/register')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & 0x100000:
        imm -= 0x200000
    target = (0xcff8 + imm) & 0xffffffff
    if target != 0xa00c:
        raise ValueError('reference target mismatch')
    return target


def decode_call(code, offset, pc):
    if offset < 0 or offset + 8 > len(code):
        raise ValueError('call outside function')
    a = int.from_bytes(code[offset:offset+4], 'little')
    j = int.from_bytes(code[offset+4:offset+8], 'little')
    if a & 0xfff != 0x097 or j & 0xfffff != 0x080e7:
        raise ValueError('unexpected AUIPC/JALR call')
    hi = a & 0xfffff000
    if hi & 0x80000000:
        hi -= 0x100000000
    lo = j >> 20
    if lo & 0x800:
        lo -= 0x1000
    return (pc + hi + lo) & 0xfffffffe


def decode_lbu(raw):
    if len(raw) != 4:
        raise ValueError('expected four-byte load')
    word = int.from_bytes(raw, 'little')
    if word & 0x707f != 0x4003:
        raise ValueError('expected lbu')
    imm = word >> 20
    if imm & 0x800:
        imm -= 0x1000
    return ((word >> 7) & 31, (word >> 15) & 31, imm)


def validate_seam_loads(code, offset):
    if offset < 4 or offset + 12 > len(code):
        raise ValueError('seam loads outside function')
    if (decode_lbu(code[offset-4:offset]) != (10, 9, 7) or
            decode_lbu(code[offset+8:offset+12]) != (10, 9, 7)):
        raise ValueError('unexpected seam loads')


def call_relocation(elf, fn):
    found = [r for r in elf.relocations if elf.symbols[r['symbol']]['name'] == 'p_a00c']
    if len(found) != 1:
        raise ValueError('expected exactly one p_a00c relocation')
    r = found[0]
    off = r['offset'] - fn['value']
    if r['section'] != fn['section'] or r['type'] != 19 or r['addend'] != 0 or off < 4 or off + 12 > fn['size']:
        raise ValueError('invalid enclosing call relocation/extent')
    return off


def symbol(elf, name):
    xs = [s for s in elf.symbols if s['name'] == name]
    if len(xs) != 1:
        raise ValueError('missing/ambiguous symbol: ' + name)
    return xs[0]


def function_bytes(elf, fn):
    if not 0 < fn['section'] < len(elf.sections) or fn['info'] & 15 != 2:
        raise ValueError('function symbol metadata')
    sec = elf.sections[fn['section']]
    off = fn['value'] - sec['address']
    if sec['type'] != 1 or sec['flags'] & 6 != 6 or off < 0 or not fn['size'] or off + fn['size'] > sec['size']:
        raise ValueError('function section/extent')
    return elf.data(sec)[off:off + fn['size']]


def main():
    inputs = {p: check((ROOT / p).read_bytes(), h) for p, h in PINS.items()}
    image = inputs[next(p for p in PINS if p.endswith('.bin'))]
    reference(image)
    for name, digest in HASHES.items():
        check((TOOLS / name).read_bytes(), digest)
    reader = types.ModuleType('pinned_elf_reader')
    exec(compile(inputs['experiments/v4160-bf13-backed-release/elf.py'], 'pinned elf reader', 'exec'), reader.__dict__)
    flags = json.loads(inputs['src/source-build-manifest.json'])['code_profiles']['queue-consumer-a0-a5']['c']
    removed = [f for f in flags if f.startswith('-ffixed-x')]
    if len(removed) != 25:
        raise ValueError('unexpected fixed-register flags')
    flags = [f for f in flags if f not in removed]
    env = {k: os.environ[k] for k in ('SystemRoot', 'TEMP', 'TMP') if k in os.environ}
    env['PATH'] = str(TOOLS)
    commands = []
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as tmp:
        d = Path(tmp)
        src, obj, out = d/'enclosing.c', d/'enclosing.o', d/'enclosing.elf'
        src.write_bytes(inputs['experiments/v4160-cf96-enclosing-c-local/enclosing.c'])
        def run(args):
            p = subprocess.run([str(x) for x in args], cwd=d, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
            commands.append({'argv': [str(x).replace(str(d), '<work>') for x in args], 'exit': p.returncode, 'stderr': p.stderr.strip()})
            return p
        if run([TOOLS/'clang.exe', '--no-default-config', *flags, '-c', src, '-o', obj]).returncode:
            raise ValueError('compile failed: ' + commands[-1]['stderr'])
        eo = reader.ELF(obj.read_bytes())
        if eo.header[0] != 1:
            raise ValueError('expected ET_REL')
        fo = symbol(eo, 'enclosing')
        oc = function_bytes(eo, fo)
        offset = call_relocation(eo, fo)
        base = [TOOLS/'ld.lld.exe', '-m', 'elf32lriscv', '--no-relax', '-e', 'enclosing', '--section-start=.text=0xcf96']
        p = run([*base, *['--defsym=%s=%#x' % (k, v) for k, v in TARGETS.items() if k != 'p_a00c'], obj, '-o', d/'missing.elf'])
        if p.returncode == 0 or 'undefined symbol: p_a00c' not in p.stderr:
            raise ValueError('missing provider control failed')
        if run([*base, *['--defsym=%s=%#x' % item for item in TARGETS.items()], obj, '-o', out]).returncode:
            raise ValueError('link failed: ' + commands[-1]['stderr'])
        el = reader.ELF(out.read_bytes())
        if el.header[0] != 2 or el.relocations:
            raise ValueError('expected resolved ET_EXEC')
        fn = symbol(el, 'enclosing')
        code = function_bytes(el, fn)
        if fn['value'] != 0xcf96 or fn['size'] != fo['size'] or symbol(el, 'p_a00c')['value'] != 0xa00c:
            raise ValueError('linked symbol mismatch')
        if oc[offset-4:offset] != code[offset-4:offset] or oc[offset+8:offset+12] != code[offset+8:offset+12]:
            raise ValueError('seam adjacency changed by link')
        for delta, mask in ((0, 0xfff), (4, 0xfffff)):
            if (int.from_bytes(oc[offset+delta:offset+delta+4], 'little') & mask) != (int.from_bytes(code[offset+delta:offset+delta+4], 'little') & mask):
                raise ValueError('link changed call non-immediate bits')
        if decode_call(code, offset, fn['value'] + offset) != 0xa00c:
            raise ValueError('linked target mismatch')
        validate_seam_loads(code, offset)
        changed = bytearray(image); changed[0xcff4-0x8000] ^= 1
        try:
            reference(changed)
        except ValueError:
            pass
        else:
            raise ValueError('altered reference control failed')
        window = code[offset-4:offset+12]
        result = {'status': 'OBSERVATION_NOT_EQUIVALENCE', 'reference_start': '0xcff4', 'reference_hex': REF.hex(), 'reference_call': '0xcff8', 'reference_target': '0xa00c', 'reference_return': '0xcffc', 'function_start': hex(fn['value']), 'function_size': fn['size'], 'function_hex': code.hex(), 'call_offset': offset, 'call_address': hex(fn['value']+offset), 'call_target': '0xa00c', 'return_address': hex(fn['value']+offset+8), 'candidate_call_relative_window_hex': window.hex(), 'object_call_hex': oc[offset:offset+8].hex(), 'linked_call_hex': code[offset:offset+8].hex(), 'same_offset_differences_first_12': [{'offset': i, 'reference': '%02x' % a, 'candidate': '%02x' % b} for i, (a, b) in enumerate(zip(REF, window)) if a != b], 'all_object_relocations': [{'offset': hex(r['offset']), 'type': r['type'], 'symbol': eo.symbols[r['symbol']]['name'], 'addend': r['addend']} for r in eo.relocations], 'removed_flags': removed, 'commands': commands, 'negative_controls': {'missing_provider': 'rejected', 'altered_reference': 'rejected'}}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
