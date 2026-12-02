"""Offline differential check against a read-only, pinned firmware image."""
import ctypes
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
EXPECTED_CODE = bytes.fromhex('0547637527d1834704006385e70299cf')
IMAGE = HERE.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x14b8c
IMAGE_BASE = 0x8000
MASK = 0xffffffff
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'


def image_code(image):
    if hashlib.sha256(image).hexdigest() != SHA256:
        raise ValueError('firmware image hash mismatch')
    code = image[BASE - IMAGE_BASE:BASE - IMAGE_BASE + 16]
    if code != EXPECTED_CODE:
        raise ValueError('instruction window mismatch')
    return code


def signed(x, n):
    return x - (1 << n) if x & (1 << (n - 1)) else x


def oracle(code, initial, byte):
    r = initial[:]
    pc, events, steps = BASE, [], 0
    while BASE <= pc < BASE + len(code):
        steps += 1
        if steps > 5:
            raise ValueError('instruction limit')
        off = pc - BASE
        h = int.from_bytes(code[off:off + 2], 'little')
        if len(code[off:off + 2]) != 2:
            raise ValueError('truncated instruction')
        if h & 3 != 3:
            funct = h >> 13
            if h & 3 == 1 and funct == 2:  # C.LI
                rd = (h >> 7) & 31
                imm = signed(((h >> 2) & 31) | (((h >> 12) & 1) << 5), 6)
                if rd == 0:
                    raise ValueError('reserved C.LI')
                r[rd] = imm & MASK
                pc += 2
            elif h & 3 == 1 and funct == 6:  # C.BEQZ
                rs = 8 + ((h >> 7) & 7)
                imm = (((h >> 12) & 1) << 8 | ((h >> 10) & 3) << 3 |
                       ((h >> 5) & 3) << 6 | ((h >> 3) & 3) << 1 | ((h >> 2) & 1) << 5)
                pc += signed(imm, 9) if r[rs] == 0 else 2
            else:
                raise ValueError('unsupported compressed instruction')
        else:
            raw = code[off:off + 4]
            if len(raw) != 4:
                raise ValueError('truncated instruction')
            w = int.from_bytes(raw, 'little')
            op, f = w & 127, (w >> 12) & 7
            rs1, rs2 = (w >> 15) & 31, (w >> 20) & 31
            if op == 3 and f == 4:  # LBU
                rd = (w >> 7) & 31
                address = (r[rs1] + signed(w >> 20, 12)) & MASK
                events.append((pc, address, byte))
                if rd:
                    r[rd] = byte
                pc += 4
            elif op == 0x63 and f in (0, 7):  # BEQ, BGEU
                imm = (((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 |
                       ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1)
                take = r[rs1] == r[rs2] if f == 0 else r[rs1] >= r[rs2]
                pc += signed(imm, 13) if take else 4
            else:
                raise ValueError('unsupported RV32 instruction')
        r[0] = 0
    return r, pc & MASK, events


def check_dll(path, code, expected_mismatches):
    dll = ctypes.CDLL(str(path))
    cbtype = ctypes.CFUNCTYPE(ctypes.c_uint8, ctypes.c_void_p, ctypes.c_uint32)
    dll.dispatch.argtypes = [ctypes.POINTER(ctypes.c_uint32), cbtype, ctypes.c_void_p]
    dll.dispatch.restype = ctypes.c_uint32
    mismatches = 0
    for base in (0, 0x12345678, 0xffffffff):
        for s2 in (0, 1, 2, 0xffffffff):
            for value in range(256):
                regs = [((i * 0x1020304) ^ 0xabcdef12) & MASK for i in range(32)]
                regs[0], regs[8], regs[18] = 0, base, s2
                expected = oracle(code, regs, value)
                events = []
                def read8(_ctx, address):
                    events.append((0x14b92, address, value))
                    return value
                callback = cbtype(read8)
                actual_regs = (ctypes.c_uint32 * 32)(*regs)
                pc = dll.dispatch(actual_regs, callback, None)
                actual = (list(actual_regs), pc, events)
                if actual != expected:
                    mismatches += 1
                    if expected_mismatches == 0:
                        raise RuntimeError(f'mismatch base={base:x} s2={s2:x} byte={value:x}: {actual!r} != {expected!r}')
    if mismatches != expected_mismatches:
        raise RuntimeError(f'negative control count: expected {expected_mismatches}, got {mismatches}')
    ctypes.windll.kernel32.FreeLibrary.argtypes = [ctypes.c_void_p]
    ctypes.windll.kernel32.FreeLibrary.restype = ctypes.c_int
    if not ctypes.windll.kernel32.FreeLibrary(dll._handle):
        raise RuntimeError('FreeLibrary failed')
    return mismatches


def main():
    image = IMAGE.read_bytes()
    code = image_code(image)
    for index in (0, BASE - IMAGE_BASE, len(image) - 1):
        changed_image = bytearray(image)
        changed_image[index] ^= 1
        try:
            image_code(changed_image)
        except ValueError as exc:
            if str(exc) != 'firmware image hash mismatch': raise
        else:
            raise RuntimeError('image mutation accepted')
    # Decoder sensitivity and fail-closed tests, independent of the C model.
    regs = [0] * 32
    regs[18] = 2
    for index, bit in ((0, 4), (2, 0x80), (6, 0x80), (10, 0x80), (14, 4)):
        changed = bytearray(code)
        changed[index] ^= bit
        detected = False
        for s2 in (0, 1, 2):
            for value in (0, 1, 2):
                regs[18] = s2
                try:
                    result = oracle(changed, regs, value)
                except ValueError:
                    detected = True
                    continue
                if result != oracle(code, regs, value):
                    detected = True
        if not detected:
            raise RuntimeError(f'decoder mutation at {index} survived')
    regs[18] = 2
    bad = bytearray(code)
    bad[0:2] = b'\x00\x00'
    try:
        oracle(bad, regs, 1)
    except ValueError:
        pass
    else:
        raise RuntimeError('unknown instruction accepted')
    source = (HERE / 'model.c').read_text(encoding='utf-8')
    mutations = [('r[18] <= 1', 'r[18] < 1'),
                 ('r[15] == r[14]', 'r[15] != r[14]'),
                 ('read8(ctx, r[8])', 'read8(ctx, r[8] + 1u)'),
                 ('if (r[15] == 0) return 0x14bb8u;', 'if (r[15] == 0) return 0x14b9cu;'),
                 ('if (r[18] <= 1) return 0x14098u;', 'if (r[18] <= 1) { r[15] = 0; return 0x14098u; }'),
                 ('r[14] = 1;', 'r[14] = 1; r[31] = 0;')]
    counts = [768, 1536, 1536, 6, 1536, 3072]
    variants = [('baseline', source, 0)]
    for i, (old, new) in enumerate(mutations):
        if source.count(old) != 1:
            raise RuntimeError('mutation target not unique')
        variants.append((f'mutant{i}', source.replace(old, new), counts[i]))
    with tempfile.TemporaryDirectory(prefix='tsl9-dispatch-build-') as td:
        temp = Path(td)
        for mode in ('c11', 'c++17'):
            for name, text, expected_mismatches in variants:
                src = temp / (name + ('.c' if mode == 'c11' else '.cpp'))
                lib = temp / (mode.replace('+', 'p') + name + '.dll')
                src.write_text(text, encoding='utf-8')
                std = '/std:c11' if mode == 'c11' else '/std:c++17'
                cmd = f'call "{VCVARS}" >nul && cl /nologo /W4 /WX {std} /LD "{src}" /link /OUT:"{lib}"'
                result = subprocess.run(cmd, shell=True, cwd=temp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
                if result.returncode:
                    raise RuntimeError(f'compiler failed: {result.stdout}')
                count = check_dll(lib, code, expected_mismatches)
                print(f'{mode} {name}: {"passed 3072 cases" if name == "baseline" else str(count) + " mismatches detected"}')
    print('PASS: full-image SHA-256, three image mutations, decoder controls and unknown-instruction rejection')


if __name__ == '__main__':
    main()
