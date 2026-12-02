"""Offline composition through the predicate and its bounded continuation."""
import ctypes as C
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('getter_composition', ROOT / 'experiments/v4160-response-dispatch-getter-next/model.py')
base = importlib.util.module_from_spec(spec)
_previous = sys.dont_write_bytecode
try:
    sys.dont_write_bytecode = True
    spec.loader.exec_module(base)
finally:
    sys.dont_write_bytecode = _previous

MASK = 0xffffffff
READ = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint32, C.c_uint32)
MEM = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint32, C.c_uint32, C.c_uint32, C.c_uint32)

class PredicateState(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ('gp', 'ra', 'a0', 'a4', 'a5', 'pc')]

class AfterState(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ('sp', 's0', 'ra', 'a0', 'a1', 'a2', 'a5', 'pc')]


def compose(image, registers, memory, provider, entry, getter, next_branch, predicate, after):
    out = base.compose(image, registers, memory, provider, entry, getter, next_branch)
    out.update(predicate=None, after=None)
    nxt = out['next']
    if nxt is None or nxt['pc'] != 0x821e:
        return out
    mem, regs = nxt['memory'], nxt['registers']
    events = list(nxt['events'])
    missing = []
    errors = []

    def access(addr, size, write=0, value=0):
        if write:
            value &= (1 << (8 * size)) - 1
            for i in range(size):
                mem[(addr + i) & MASK] = (value >> (8 * i)) & 255
            events.append(('write', addr, size, value))
        else:
            value = 0
            for i in range(size):
                a = (addr + i) & MASK
                if a not in mem:
                    missing.append(a)
                else:
                    value |= mem[a] << (8 * i)
            events.append(('read', addr, size, value))
        return value

    def check():
        if errors:
            raise errors[0]
        if missing:
            raise ValueError(f'unmapped memory read at 0x{missing[0]:08x}')

    @READ
    def read(_ctx, addr, size):
        try:
            return C.c_uint32(access(addr, size)).value
        except Exception as exc:
            if not errors:
                errors.append(exc)
            return 0

    pnames = ('gp', 'ra', 'a0', 'a4', 'a5')
    ps = PredicateState(*(regs[n] for n in pnames), nxt['pc'])
    predicate.argtypes = [C.POINTER(PredicateState), READ, C.c_void_p]
    predicate.restype = None
    predicate(C.byref(ps), read, None)
    check()
    regs = dict(regs, **{n: getattr(ps, n) for n in pnames})
    out['predicate'] = {'pc': ps.pc, 'registers': regs, 'events': list(events), 'memory': mem}
    if ps.pc != 0x12a26:
        return out
    names = ('sp', 's0', 'ra', 'a0', 'a1', 'a2', 'a5')
    for name in names:
        if name not in regs:
            raise ValueError(f'missing register {name} at after predicate')

    @MEM
    def callback(_ctx, addr, size, write, value):
        try:
            return C.c_uint32(access(addr, size, write, value)).value
        except Exception as exc:
            if not errors:
                errors.append(exc)
            return 0

    state = AfterState(*(regs[n] for n in names), ps.pc)
    after.argtypes = [C.POINTER(AfterState), MEM, C.c_void_p]
    after.restype = None
    after(C.byref(state), callback, None)
    check()
    regs = dict(regs, **{n: getattr(state, n) for n in names})
    out['after'] = {'pc': state.pc, 'registers': regs, 'events': list(events), 'memory': mem}
    return out
