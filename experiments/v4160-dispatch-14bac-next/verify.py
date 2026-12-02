import ctypes as C
import hashlib
import random
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE = HERE.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOW = bytes.fromhex('ef20b07e83471400e1c7efe02fcd91a0')
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
MASK = 0xffffffff
READ = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_uint32, C.POINTER(C.c_uint8))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sign(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(code):
    require(len(code) == 16, 'bad window length')
    jal = int.from_bytes(code[:4], 'little')
    require((jal & 0xfff) == 0x0ef, 'not jal ra')
    j = ((jal >> 31) << 20 | ((jal >> 12) & 255) << 12 |
         ((jal >> 20) & 1) << 11 | ((jal >> 21) & 1023) << 1)
    call_target = (0x14ba8 + sign(j, 21)) & MASK
    load = int.from_bytes(code[4:8], 'little')
    require((load & 127) == 3 and (load >> 12 & 7) == 4, 'not lbu')
    rd, rs1, imm = load >> 7 & 31, load >> 15 & 31, sign(load >> 20, 12)
    branch = int.from_bytes(code[8:10], 'little')
    require((branch & 3) == 1 and branch >> 13 == 6, 'not c.beqz')
    rs = 8 + (branch >> 7 & 7)
    b = ((branch >> 12 & 1) << 8 | (branch >> 10 & 3) << 3 |
         (branch >> 5 & 3) << 6 | (branch >> 3 & 3) << 1 | (branch >> 2 & 1) << 5)
    target = (0x14bb0 + sign(b, 9)) & MASK
    require((call_target, rd, rs1, imm, rs, target) == (0x17b92, 15, 8, 1, 15, 0x14c78), 'unexpected decoded fields')
    return rd, rs1, imm, target


def run(dll_path, code, mutant=False):
    rd, rs1, imm, target = decode(code)
    dll = C.CDLL(str(dll_path))
    dll.dispatch.argtypes = [C.POINTER(C.c_uint32), C.POINTER(C.c_uint32), READ, C.c_void_p]
    dll.dispatch.restype = C.c_int
    try:
        rng = random.Random(0x14bac)
        mismatches = 0
        for s0 in (0, 1, 0x7fffffff, 0xfffffffe, 0xffffffff):
            for value in range(256):
                for ok in (0, 1):
                    original = [rng.getrandbits(32) for _ in range(32)]
                    original[0], original[8] = 0, s0
                    regs = (C.c_uint32 * 32)(*original)
                    pc = C.c_uint32(0x14bac)
                    seen = []
                    @READ
                    def reader(_ctx, address, out):
                        seen.append(address)
                        if ok:
                            out[0] = value
                        return ok
                    result = dll.dispatch(regs, C.byref(pc), reader, None)
                    expected = original[:]
                    expected_pc = 0x14bac
                    if ok:
                        expected[rd] = value
                        expected_pc = target if value == 0 else 0x14bb2
                    good = (result == ok and list(regs) == expected and pc.value == expected_pc
                            and seen == [((original[rs1] + imm) & MASK)])
                    if not good:
                        mismatches += 1
                        if not mutant:
                            raise RuntimeError(f'mismatch s0={s0:#x} byte={value:#x} ok={ok}')
        if not mutant:
            original = list(range(32))
            regs = (C.c_uint32 * 32)(*original)
            pc = C.c_uint32(0x14bac)
            require(dll.dispatch(regs, C.byref(pc), READ(), None) == 0,
                    'null callback did not fail')
            require(list(regs) == original and pc.value == 0x14bac,
                    'null callback changed state')
        require(not mutant or mismatches, 'negative control survived')
        return mismatches
    finally:
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]
        kernel.FreeLibrary.restype = C.c_int
        if not kernel.FreeLibrary(dll._handle):
            raise C.WinError(C.get_last_error())


def main():
    image = IMAGE.read_bytes()
    require(hashlib.sha256(image).hexdigest() == SHA, 'firmware hash mismatch')
    code = image[0xcba8:0xcba8 + 16]
    require(code == WINDOW, 'firmware window mismatch')
    decode(code)
    for bad in (b'', bytes(16), code[:8] + b'\x00\x00' + code[10:]):
        try:
            decode(bad)
        except RuntimeError:
            pass
        else:
            raise RuntimeError('invalid decode accepted')
    source = (HERE / 'model.c').read_text()
    mutants = [source.replace('regs[8] + 1u', 'regs[8]'),
               source.replace('regs[15] = byte', 'regs[15] = (uint32_t)(int32_t)(int8_t)byte'),
               source.replace('byte == 0', 'byte != 0'),
               source.replace('0x14bb2u', '0x14bb4u'),
               source.replace('if (!read || !read(context, regs[8] + 1u, &byte)) return 0;',
                              'if (!read || !read(context, regs[8] + 1u, &byte)) { regs[15] = 0; return 0; }')]
    require(all(m != source for m in mutants), 'bad mutant')
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        for lang, standard in [('c', '/std:c11'), ('cpp', '/std:c++17')]:
            for opt in ('/Od', '/O2'):
                counts = []
                for i, text in enumerate([source] + mutants):
                    src = temp / f'model{i}.{lang}'
                    dll = temp / f'{lang}_{opt[1:]}_{i}.dll'
                    src.write_text(text)
                    cmd = (f'call "{VCVARS}" >nul && cl /nologo /LD {standard} {opt} '
                           f'/I"{HERE}" /Fo"{temp / "model.obj"}" /Fe"{dll}" "{src}" '
                           f'/link /EXPORT:dispatch /IMPLIB:"{temp}\\model.lib"')
                    subprocess.run(cmd, shell=True, check=True, cwd=temp.parent, stdout=subprocess.DEVNULL)
                    counts.append(run(dll, code, i != 0))
                print(lang, opt, 'baseline and mutant mismatches:', counts, flush=True)
    print('Firmware, instruction fields, targets and invalid decode checks passed; 2560 cases per build.')


if __name__ == '__main__':
    main()
