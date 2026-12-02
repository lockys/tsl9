"""Offline composition of existing bounded models; no device access."""
import ctypes as C
from contextlib import ExitStack
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EX = HERE.parent
FIRST = EX / 'v4160-dispatch-14b8c-semantic-next'
SECOND = EX / 'v4160-dispatch-14b9c-semantic-next'
POST = EX / 'v4160-dispatch-14bac-next'
PROVIDER = EX / 'v4160-dispatch-call-provider-next'
HANDOFF = EX / 'v4160-dispatch-c-handoff-next'
MASK = 0xffffffff
R = C.c_uint32 * 32
READ1 = C.CFUNCTYPE(C.c_uint8, C.c_void_p, C.c_uint32)
READ2 = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_uint32, C.POINTER(C.c_uint8))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def build(source, output, mode, tmp, helper):
    std, language = ('/std:c11', '/TC') if mode == 'C11' else ('/std:c++17', '/TP')
    cmd = (f'call "{helper.VCVARS}" >nul && cl /nologo /W4 /WX {std} {language} /LD '
           f'/I"{POST}" "{source}" /link /EXPORT:dispatch /OUT:"{output}"')
    result = subprocess.run(cmd, shell=True, cwd=tmp, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors='replace')
    require(result.returncode == 0, 'compile failed: ' + result.stdout)


def check(paths, a, b, call, fields, image, code_a, code_b, fault, helper):
    dlls = []
    with ExitStack() as cleanup:
        for path in paths:
            dll = C.CDLL(str(path))
            dlls.append(dll)
            cleanup.callback(helper.unload, dll)
        first, second, post = (d.dispatch for d in dlls)
        first.argtypes, first.restype = [C.POINTER(C.c_uint32), READ1, C.c_void_p], C.c_uint32
        second.argtypes, second.restype = [C.POINTER(C.c_uint32)], C.c_uint32
        post.argtypes = [C.POINTER(C.c_uint32), C.POINTER(C.c_uint32), READ2, C.c_void_p]
        post.restype = C.c_int
        rd, rs1, imm, zero_target = fields
        mismatches = 0
        count = 0
        # Also test early exits, which must not call the provider.
        cases = [(base, new, val, ret, present, initial, s2)
                 for base in (0, 0xfffffffe, 0xffffffff)
                 for new in (0, 0xfffffffe, 0xffffffff, 0x12345678)
                 for val in (0, 1, 255)
                 for ret in (0x14bac, 0x14bae, None)
                 for present in (False, True)
                 for initial, s2 in ((3, 2),)]
        cases += [(0, 7, 1, 0x14bac, True, byte, s2)
                  for byte, s2 in ((0, 2), (1, 2), (2, 2), (3, 0), (3, 1))]
        # Exercise the ordered overwriting/deletion of each extra provider write.
        # The fixed mutant matrix remains unchanged so its counts stay meaningful.
        if fault == 'baseline':
            cases += [(0, new, value, 0x14bac, present, 3, 2)
                      for new in (0x0fffffff, 0x10000000)
                      for value in (0, 1) for present in (False, True)]
        cases = [(pattern, *case) for pattern in range(3) for case in cases]
        for pattern, base, new, value, ret, present, byte, s2 in cases:
            initial = [[((i * 0x1020304) ^ 0xabcdef12) & MASK for i in range(32)],
                       [0] * 32, [MASK] * 32][pattern]
            initial[0], initial[8], initial[18] = 0, base, s2
            memory = {base: byte, 0x10000000: 0x11, 0x10000001: 0x22}
            expected_memory = memory.copy()
            expected_regs, expected_pc, expected_events = a.oracle(code_a, initial, byte)
            expected_events = [('first-read', address, v) for _, address, v in expected_events]
            if expected_pc == 0x14b9c:
                expected_regs, expected_pc = b.oracle(code_b, expected_regs)
            expected_result = None
            if expected_pc == 0x14ba8:
                expected_regs[1] = 0x14bac
                expected_events.append(('provider', 0x17b92, base, 0x14bac))
                expected_regs[8] = new
                expected_regs[1], expected_regs[10], expected_regs[11] = 0x87654321, 0x13579bdf, 0x2468ace0
                expected_memory[0x10000000] = 0x33
                expected_memory[0x10000001] = 0x44
                expected_events.extend([('write', 0x10000000, 0x33), ('write', 0x10000001, 0x44)])
                address = (new + 1) & MASK
                if present:
                    expected_memory[address] = value
                    expected_events.append(('write', address, value))
                else:
                    expected_memory.pop(address, None)
                    expected_events.append(('delete', address))
                expected_events.append(('return', ret))
                expected_pc = ret
                if ret == 0x14bac:
                    found = address in expected_memory
                    expected_events.append(('post-read', address, expected_memory.get(address)))
                    expected_result = int(found)
                    if found:
                        expected_regs[rd] = expected_memory[address]
                        expected_pc = zero_target if expected_regs[rd] == 0 else 0x14bb2
            events = []
            regs = R(*initial)
            missing_first = []
            @READ1
            def read1(_ctx, address):
                # The C signature cannot signal failure: record and reject it afterwards.
                if address not in memory:
                    missing_first.append(address)
                    return 0
                v = memory[address]
                events.append(('first-read', address, v))
                return v
            @READ2
            def read2(_ctx, address, out):
                v = memory.get(address)
                events.append(('post-read', address, v))
                if v is None:
                    return 0
                out[0] = v
                return 1
            pc = first(regs, read1, None)
            require(not missing_first, f'first-stage read missing: {missing_first!r}')
            if pc == 0x14b9c:
                pc = second(regs)
            result = None
            if pc == 0x14ba8:
                state = list(regs)
                def provider(r, mem, target):
                    events.append(('provider', target, r[8], r[1]))
                    if fault != 'omit-s0':
                        r[8] = new
                    for reg, val, name in ((1, 0x87654321, 'omit-ra'),
                                           (10, 0x13579bdf, 'omit-a0'),
                                           (11, 0x2468ace0, 'omit-a1')):
                        if fault != name:
                            r[reg] = val
                    for address, val, name in ((0x10000000, 0x33, 'omit-memory-1'),
                                               (0x10000001, 0x44, 'omit-memory-2')):
                        if fault not in (name, 'omit-both-memory'):
                            mem[address] = val
                            events.append(('write', address, val))
                    address = (new + 1) & MASK
                    if present:
                        mem[address] = value
                        events.append(('write', address, value))
                    else:
                        mem.pop(address, None)
                        events.append(('delete', address))
                    events.append(('return', ret))
                    return ret
                pc = call.run(image, state, memory, provider)
                regs = R(*state)
                if pc == 0x14bac:
                    cpc = C.c_uint32(pc)
                    result = post(regs, C.byref(cpc), read2, None)
                    pc = cpc.value
            actual = (list(regs), pc, memory, events, result)
            expected = (expected_regs, expected_pc, expected_memory, expected_events, expected_result)
            count += 1
            differs = actual != expected
            reaches_call = s2 > 1 and byte == 3
            expected_difference = (
                fault == 'branch' and reaches_call and ret == 0x14bac and expected_result == 1
                or fault == 'omit-s0' and reaches_call and new != base
                or fault in ('omit-ra', 'omit-a0', 'omit-a1', 'omit-memory-1',
                             'omit-memory-2', 'omit-both-memory') and reaches_call
            )
            if differs != expected_difference:
                raise RuntimeError(f'{fault} unexpected result for case {pattern, base, new, value, ret, present, byte, s2}:\nactual={actual!r}\nexpected={expected!r}')
            if differs:
                mismatches += 1
        expected_mismatches = {'baseline': 0, 'branch': 108, 'omit-s0': 486,
                               'omit-ra': 648, 'omit-a0': 648, 'omit-a1': 648,
                               'omit-memory-1': 648, 'omit-memory-2': 648,
                               'omit-both-memory': 648}
        require(count == (687 if fault == 'baseline' else 663) and mismatches == expected_mismatches[fault],
                f'{fault}: unexpected case or mismatch count: {count}, {mismatches}')
        return count, mismatches


def main():
    a = load(FIRST / 'verify.py', 'first_oracle')
    b = load(SECOND / 'verify.py', 'second_oracle')
    call = load(PROVIDER / 'model.py', 'call_provider')
    post_oracle = load(POST / 'verify.py', 'post_oracle')
    helper = load(HANDOFF / 'verify.py', 'handoff_helper')
    image = a.IMAGE.read_bytes()
    code_a, code_b = a.image_code(image), b.image_code(image)
    window = image[0xcba8:0xcba8 + 16]
    require(window == post_oracle.WINDOW, 'post instruction window mismatch')
    fields = post_oracle.decode(window)
    require(fields == (15, 8, 1, 0x14c78), 'unexpected post fields')
    source = (POST / 'model.c').read_text(encoding='utf-8')
    old, new = 'byte == 0', 'byte != 0'
    require(source.count(old) == 1, 'mutation target not unique')
    with tempfile.TemporaryDirectory(prefix='dispatch-cross-call-') as tmp:
        temp = Path(tmp)
        bad = temp / 'faulty.c'
        bad.write_text(source.replace(old, new), encoding='utf-8')
        for mode in ('C11', 'C++17'):
            paths = [temp / f'{i}.dll' for i in range(4)]
            for src, out in zip((FIRST / 'model.c', SECOND / 'model.c', POST / 'model.c', bad), paths):
                build(src, out, mode, temp, helper)
            for fault in ('baseline', 'branch', 'omit-s0', 'omit-ra', 'omit-a0', 'omit-a1',
                          'omit-memory-1', 'omit-memory-2', 'omit-both-memory'):
                last = paths[3] if fault == 'branch' else paths[2]
                count, mismatches = check([paths[0], paths[1], last], a, b, call, fields,
                                          image, code_a, code_b, fault, helper)
                print(f'{mode} {fault}: {count} cases, {mismatches} mismatches', flush=True)
    print('PASS: pinned read-only image, decoded fields, temporary DLLs unloaded')


if __name__ == '__main__':
    main()
