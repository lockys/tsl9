#!/usr/bin/env python3
"""Finite, exact-opcode differential for the 0x130a2 continuation only."""
import ctypes as C
import hashlib
import os
from pathlib import Path
import random
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
START, END = 0x130a2, 0x130d6

class Access(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ('address', 'width', 'value', 'write')]
class State(C.Structure):
    _fields_ = [('ram', C.c_uint8 * 1024)] + [(n, C.c_uint32) for n in ('s0', 'sp', 'ra', 'pc', 'count', 'fault')] + [('access', Access * 8)]

def mem(s, address, width, value=None):
    address &= 0xffffffff
    if not 0 <= address <= 1024 - width: raise ValueError('memory access out of bounds')
    if s.count >= 8: raise ValueError('access log full')
    if value is None:
        value = int.from_bytes(bytes(s.ram[address:address+width]), 'little')
        write = 0
    else:
        value &= (1 << (8 * width)) - 1
        s.ram[address:address+width] = value.to_bytes(width, 'little')
        write = 1
    s.access[s.count] = Access(address, width, value, write)
    s.count += 1
    return value

# This is deliberately NOT a general RISC-V decoder: accept only these complete
# encodings, interpret each once in sequence, and reject every unknown opcode.
OPS = {
    bytes.fromhex(k): v for k, v in [
        ('9307a005', 'li5a'), ('a30ff40e', 'sb255'), ('1c40', 'lw0'),
        ('3717ff00', 'lui4'), ('13070780', 'addi4'), ('93f70720', 'and5'),
        ('d98f', 'or5'), ('1cc0', 'sw0'), ('9967', 'lui5'),
        ('9387f70f', 'addi5'), ('2312f400', 'sh4'), ('d147', 'li14'),
        ('2303f400', 'sb6'), ('2244', 'restore8'), ('b240', 'restore12'),
        ('4101', 'sp16'), ('6ff01ff8', 'tail') ]}

class InstructionRejected(ValueError):
    """The finite decoder rejected a changed instruction or control position."""


def decode(code, s):
    s.count = 0
    s.access = (Access * 8)()
    pc = START
    a4 = a5 = 0
    while pc < END:
        off = pc - START
        if off + 2 > len(code): raise InstructionRejected('truncated instruction')
        width = 4 if code[off] & 3 == 3 else 2
        raw = bytes(code[off:off+width])
        if len(raw) != width or raw not in OPS: raise InstructionRejected('unsupported encoding at %x' % pc)
        op = OPS[raw]
        if op == 'li5a': a5 = 0x5a
        elif op == 'sb255': mem(s, s.s0 + 255, 1, a5)
        elif op == 'lw0': a5 = mem(s, s.s0, 4)
        elif op == 'lui4': a4 = 0xff1000
        elif op == 'addi4': a4 = (a4 - 2048) & 0xffffffff
        elif op == 'and5': a5 &= 512
        elif op == 'or5': a5 |= a4
        elif op == 'sw0': mem(s, s.s0, 4, a5)
        elif op == 'lui5': a5 = 0x6000
        elif op == 'addi5': a5 += 255
        elif op == 'sh4': mem(s, s.s0 + 4, 2, a5)
        elif op == 'li14': a5 = 20
        elif op == 'sb6': mem(s, s.s0 + 6, 1, a5)
        elif op == 'restore8': s.s0 = mem(s, s.sp + 8, 4)
        elif op == 'restore12': s.ra = mem(s, s.sp + 12, 4)
        elif op == 'sp16': s.sp = (s.sp + 16) & 0xffffffff
        elif op == 'tail':
            if pc != 0x130d2 or pc + width != END: raise InstructionRejected('tail location')
            s.pc = 0x13052
            return
        pc += width
    raise InstructionRejected('missing tail')

def clone(s): return State.from_buffer_copy(bytes(s))
def equal(a, b): return bytes(a) == bytes(b)

def compile_dll(lang, opt, mutant=None):
    vcvars = Path(r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat')
    if not vcvars.exists(): raise RuntimeError('MSVC vcvars64.bat not found')
    name = '%s-%s%s' % (lang, opt, '-' + mutant if mutant else '')
    dll = HERE / (name + '.dll')
    # All compiler artifacts and temporary files stay within this experiment.
    flags = '/TC /std:c11' if lang == 'c' else '/TP /std:c++17'
    cmd = 'call "%s" >nul && cl /nologo /LD %s /%s %s /Fo"%s" /Fe"%s" "%s" /link /IMPLIB:"%s"' % (vcvars, flags, opt, '/DMUTATE_' + mutant if mutant else '', HERE / (name+'.obj'), dll, HERE / 'candidate.c', HERE / (name+'.lib'))
    env = os.environ.copy(); env['TMP'] = env['TEMP'] = str(HERE)
    result = subprocess.run(cmd, shell=True, cwd=HERE, env=env, capture_output=True, timeout=60)
    if result.returncode: raise RuntimeError(repr(result.stdout) + repr(result.stderr))
    library = C.CDLL(str(dll)); fn = library.candidate
    fn.argtypes = [C.POINTER(State)]; fn.restype = None
    return library, fn

def main():
    image = BIN.read_bytes()
    if hashlib.sha256(image).hexdigest() != SHA: raise ValueError('BIN SHA mismatch')
    code = image[START-0x8000:END-0x8000]
    rng = random.Random(0x130a2)
    cases = []
    # Explicit stack/data overlap, including overwritten saved s0/ra; plus random cases.
    for s0, sp in [(256,248), (256,244), (256,503), (0,0), (512,768)] + [(0, sp) for sp in range(0xfffffff8, 0x100000000)] + [(rng.randrange(0,769), rng.randrange(0,1009)) for _ in range(400)]:
        s = State(); s.ram[:] = rng.randbytes(1024); s.s0 = s0; s.sp = sp; s.ra = rng.getrandbits(32); s.pc = START
        s.count = 0xffffffff; s.access[7] = Access(1, 2, 3, 4)
        s.fault = 7 if sp >= 0xfffffff8 else 0
        cases.append(s)
    refs = []
    for original in cases:
        ref = clone(original); decode(code, ref); refs.append(ref)
    libraries = []
    for lang in ('c', 'cpp'):
        for opt in ('Od', 'O2'):
            lib, fn = compile_dll(lang, opt); libraries.append(lib)
            for i, (original, ref) in enumerate(zip(cases, refs)):
                actual = clone(original); fn(C.byref(actual))
                if not equal(actual, ref): raise AssertionError('%s %s case %d' % (lang, opt, i))
            print(lang, opt, len(cases), 'differentials passed')
    for name in ('MASK', 'STORE', 'CONSTANT', 'RESTORE', 'TAIL'):
        lib, mutant = compile_dll('c', 'O2', name); libraries.append(lib)
        for original, ref in zip(cases, refs):
            actual = clone(original); mutant(C.byref(actual))
            if not equal(actual, ref): break
        else: raise AssertionError('candidate mutant survived: ' + name)
        print('candidate mutant detected:', name)
    # Every one-bit change must be rejected or change observable behaviour on cases.
    rejected = detected = 0
    for i in range(len(code)):
        for bit in range(8):
            changed = bytearray(code); changed[i] ^= 1 << bit
            try:
                for s, ref in zip(cases, refs):
                    actual = clone(s); decode(changed, actual)
                    if not equal(actual, ref): detected += 1; break
                else: raise AssertionError('undetected byte mutation %d:%d' % (i, bit))
            except InstructionRejected: rejected += 1
    print('byte mutants rejected:', rejected, 'behaviourally detected:', detected)
    print('fixed BIN SHA-256:', SHA)
if __name__ == '__main__': main()
