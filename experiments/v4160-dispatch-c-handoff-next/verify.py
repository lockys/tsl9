"""Offline differential check of the two compiled dispatch models in sequence."""
import ctypes
import importlib.util
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parent
FIRST = EXPERIMENTS / 'v4160-dispatch-14b8c-semantic-next'
SECOND = EXPERIMENTS / 'v4160-dispatch-14b9c-semantic-next'
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
CB = ctypes.CFUNCTYPE(ctypes.c_uint8, ctypes.c_void_p, ctypes.c_uint32)
REGS = ctypes.c_uint32 * 32


def load_oracle(path, name):
    spec = importlib.util.spec_from_file_location(name, path / 'verify.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compile_dll(source, output, mode, directory):
    std, lang = ('/std:c11', '/TC') if mode == 'C11' else ('/std:c++17', '/TP')
    cmd = (f'call "{VCVARS}" >nul && cl /nologo /W4 /WX {std} {lang} /LD '
           f'"{source}" /link /OUT:"{output}"')
    result = subprocess.run(cmd, shell=True, cwd=directory, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors='replace')
    if result.returncode:
        raise RuntimeError('compiler failed: ' + result.stdout)


def unload(dll):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.FreeLibrary.argtypes = [ctypes.c_void_p]
    kernel.FreeLibrary.restype = ctypes.c_int
    if not kernel.FreeLibrary(dll._handle):
        raise ctypes.WinError(ctypes.get_last_error())


def check(first_path, second_path, a, b, code_a, code_b, mutant):
    first = ctypes.CDLL(str(first_path))
    second = None
    try:
        second = ctypes.CDLL(str(second_path))
        first.dispatch.argtypes = [ctypes.POINTER(ctypes.c_uint32), CB, ctypes.c_void_p]
        first.dispatch.restype = ctypes.c_uint32
        second.dispatch.argtypes = [ctypes.POINTER(ctypes.c_uint32)]
        second.dispatch.restype = ctypes.c_uint32
        mismatches = 0
        handoffs = 0
        cases = 0
        for address in (0, 0x12345678, 0xffffffff):
            for s2 in (0, 1, 2, 0xffffffff):
                for value in range(256):
                    regs = [((i * 0x1020304) ^ 0xabcdef12) & 0xffffffff for i in range(32)]
                    regs[0], regs[8], regs[18] = 0, address, s2
                    expected_regs, expected_pc, expected_events = a.oracle(code_a, regs, value)
                    if expected_pc == 0x14b9c:
                        expected_regs, expected_pc = b.oracle(code_b, expected_regs)
                    events = []
                    def read8(_ctx, addr):
                        events.append((0x14b92, addr, value))
                        return value
                    callback = CB(read8)
                    actual_regs = REGS(*regs)
                    pc = first.dispatch(actual_regs, callback, None)
                    if pc == 0x14b9c:
                        handoffs += 1
                        pc = second.dispatch(actual_regs)
                    actual = (list(actual_regs), pc, events)
                    expected = (expected_regs, expected_pc, expected_events)
                    cases += 1
                    if actual != expected:
                        mismatches += 1
                        if not mutant:
                            raise RuntimeError(f'mismatch address={address:#x} s2={s2:#x} byte={value:#x}: {actual!r} != {expected!r}')
                    if not mutant and s2 > 1 and value in (2, 3):
                        target = 0x14c50 if value == 2 else 0x14ba8
                        if pc != target or actual_regs[14] != value or actual_regs[15] != value:
                            raise RuntimeError(f'explicit byte {value:#x} handoff failed')
        if handoffs != 1524 or (mutant and mismatches != 1524):
            raise RuntimeError(f'unexpected handoff or mutant count: {handoffs}, {mismatches}')
        return cases, handoffs, mismatches
    finally:
        try:
            if second is not None:
                unload(second)
        finally:
            unload(first)


def main():
    a = load_oracle(FIRST, 'oracle_14b8c')
    b = load_oracle(SECOND, 'oracle_14b9c')
    image = a.IMAGE.read_bytes()
    code_a, code_b = a.image_code(image), b.image_code(image)
    source = (SECOND / 'model.c').read_text(encoding='utf-8')
    old, new = 'r[15] == r[14]', 'r[15] != r[14]'
    if source.count(old) != 1:
        raise RuntimeError('mutation target not unique')
    with tempfile.TemporaryDirectory(prefix='dispatch-c-handoff-') as tmp:
        directory = Path(tmp)
        faulty = directory / 'faulty.c'
        faulty.write_text(source.replace(old, new), encoding='utf-8')
        for mode in ('C11', 'C++17'):
            first = directory / (mode.replace('+', 'p') + '-first.dll')
            second = directory / (mode.replace('+', 'p') + '-second.dll')
            bad = directory / (mode.replace('+', 'p') + '-bad.dll')
            compile_dll(FIRST / 'model.c', first, mode, directory)
            compile_dll(SECOND / 'model.c', second, mode, directory)
            compile_dll(faulty, bad, mode, directory)
            for label, path, mutant in (('baseline', second, False), ('faulty branch', bad, True)):
                cases, handoffs, mismatches = check(first, path, a, b, code_a, code_b, mutant)
                print(f'{mode} {label}: {cases} cases, {handoffs} handoffs, {mismatches} mismatches', flush=True)
    print('PASS: pinned image and instruction windows; temporary DLLs unloaded and removed')


if __name__ == '__main__':
    main()
