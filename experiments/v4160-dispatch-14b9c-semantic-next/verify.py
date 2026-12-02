"""Compare a host projection with a bounded decoder of pinned firmware bytes."""
import ctypes
import hashlib
import random
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE = HERE.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
CODE = bytes.fromhex('09476389e70a0d47639ae7ce')
BASE, IMAGE_BASE, MASK = 0x14b9c, 0x8000, 0xffffffff
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'


def image_code(image):
    if hashlib.sha256(image).hexdigest() != SHA:
        raise ValueError('firmware image hash mismatch')
    code = image[BASE - IMAGE_BASE:BASE - IMAGE_BASE + len(CODE)]
    if code != CODE:
        raise ValueError('instruction window mismatch')
    return code


def signed(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x


def oracle(code, initial):
    if len(code) != len(CODE) or len(initial) != 32 or initial[0] != 0:
        raise ValueError('invalid input')
    r = initial[:]
    pc = BASE
    for _ in range(4):
        if not BASE <= pc < BASE + len(code):
            return r, pc & MASK
        off = pc - BASE
        if off & 1 or off + 2 > len(code):
            raise ValueError('invalid instruction boundary')
        h = int.from_bytes(code[off:off + 2], 'little')
        if h & 3 != 3:
            if h & 3 != 1 or h >> 13 != 2:
                raise ValueError('unsupported compressed instruction')
            rd = (h >> 7) & 31
            if not rd:
                raise ValueError('reserved C.LI')
            imm = ((h >> 2) & 31) | (((h >> 12) & 1) << 5)
            r[rd] = signed(imm, 6) & MASK
            pc += 2
        else:
            if off + 4 > len(code):
                raise ValueError('truncated instruction')
            w = int.from_bytes(code[off:off + 4], 'little')
            op, f = w & 127, (w >> 12) & 7
            if op != 0x63 or f not in (0, 1):
                raise ValueError('unsupported RV32 instruction')
            rs1, rs2 = (w >> 15) & 31, (w >> 20) & 31
            imm = (((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 |
                   ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1)
            equal = r[rs1] == r[rs2]
            pc += signed(imm, 13) if equal == (f == 0) else 4
    if not BASE <= pc < BASE + len(code):
        return r, pc & MASK
    raise ValueError('instruction limit')


def cases():
    rng = random.Random(0x14b9c)
    values = list(range(256)) + [0x100, 0x102, 0x103, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff]
    for state in range(8):
        for value in values:
            regs = [rng.getrandbits(32) for _ in range(32)]
            regs[0], regs[15] = 0, value
            yield state, value, regs


def check(path, code, mutant):
    dll = ctypes.CDLL(str(path))
    dll.dispatch.argtypes = [ctypes.POINTER(ctypes.c_uint32)]
    dll.dispatch.restype = ctypes.c_uint32
    mismatches = 0
    for state, value, regs in cases():
        expected = oracle(code, regs)
        actual_regs = (ctypes.c_uint32 * 32)(*regs)
        pc = dll.dispatch(actual_regs)
        if (list(actual_regs), pc) != expected:
            mismatches += 1
            if not mutant:
                raise RuntimeError(f'mismatch state={state} a5={value:#x}')
    if mutant and not mismatches:
        raise RuntimeError('negative control survived')
    ctypes.windll.kernel32.FreeLibrary.argtypes = [ctypes.c_void_p]
    ctypes.windll.kernel32.FreeLibrary.restype = ctypes.c_int
    if not ctypes.windll.kernel32.FreeLibrary(dll._handle):
        raise RuntimeError('FreeLibrary failed')
    return mismatches


def main():
    image = IMAGE.read_bytes()
    code = image_code(image)
    for index in (0, BASE - IMAGE_BASE, len(image) - 1):
        changed = bytearray(image)
        changed[index] ^= 1
        try:
            image_code(changed)
        except ValueError:
            pass
        else:
            raise RuntimeError('image mutation accepted')
    regs = [0] * 32
    for bad in (code[:-1], b'\x00\x00' + code[2:]):
        try:
            oracle(bad, regs)
        except ValueError:
            pass
        else:
            raise RuntimeError('invalid decoder input accepted')
    source = (HERE / 'model.c').read_text(encoding='utf-8')
    changes = [('r[15] == r[14]', 'r[15] != r[14]'),
               ('r[15] != r[14]', 'r[15] == r[14]'),
               ('r[14] = 3u;', 'r[14] = 2u;'),
               ('return 0x14ba8u;', 'return 0x14bacu;'),
               ('r[14] = 2u;', 'r[14] = 2u; r[31] = 0u;'),
               ('r[15] == r[14]', '(r[15] & 255u) == r[14]')]
    variants = [('baseline', source)]
    for i, (old, new) in enumerate(changes):
        if source.count(old) != 1:
            raise RuntimeError('mutation target not unique')
        variants.append((f'mutant{i + 1}', source.replace(old, new)))
    with tempfile.TemporaryDirectory(prefix='dispatch-14b9c-') as td:
        temp = Path(td)
        for mode, std, ext in (('C11', '/std:c11', '.c'), ('C++17', '/std:c++17', '.cpp')):
            for opt in ('/Od', '/O2'):
                for name, text in variants:
                    src = temp / (name + ext)
                    lib = temp / (mode.replace('+', 'p') + opt[1:] + name + '.dll')
                    src.write_text(text, encoding='utf-8')
                    cmd = f'call "{VCVARS}" >nul && cl /nologo /W4 /WX {std} {opt} /LD "{src}" /link /OUT:"{lib}"'
                    result = subprocess.run(cmd, shell=True, cwd=temp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
                    if result.returncode:
                        raise RuntimeError('compiler failed: ' + result.stdout)
                    count = check(lib, code, name != 'baseline')
                    print(f'{mode} {opt} {name}: {count} mismatches / 2104 cases', flush=True)
    print('PASS: full SHA-256, exact 12 bytes, 3 image mutations, truncated and unsupported decoder inputs')


if __name__ == '__main__':
    main()
