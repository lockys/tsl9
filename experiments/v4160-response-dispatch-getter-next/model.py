"""Bounded offline response -> entry -> getter -> optional next composition."""
import ctypes as C
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('response_entry', ROOT / 'experiments/v4160-response-dispatch-entry-next/model.py')
base = importlib.util.module_from_spec(spec)
_previous = sys.dont_write_bytecode
try:
    sys.dont_write_bytecode = True
    spec.loader.exec_module(base)
finally:
    sys.dont_write_bytecode = _previous

MASK = 0xffffffff
LOAD = C.CFUNCTYPE(C.c_uint8, C.c_void_p, C.c_uint32)
READ16 = C.CFUNCTYPE(C.c_uint16, C.c_void_p, C.c_uint32)


class GetterState(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ('gp', 'ra', 'a0', 'pc')]


class NextState(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ('sp', 's0', 'ra', 'gp', 'a0', 'a4', 'a5', 'pc')]


def compose(image, registers, memory, provider, entry, getter, next_branch=None):
    """Functions are caller supplied and not authenticated; reads must be mapped."""
    out = base.compose(image, registers, memory, provider, entry)
    out.update(getter=None, next=None)
    if out['entry'] is None:
        return out
    e = out['entry']
    if e['pc'] != 0x81aa:
        raise ValueError('unexpected entry exit')
    r, mem = e['registers'], e['memory']
    if 'gp' not in r:
        raise ValueError('missing register gp at getter')
    events = [('store', *event) for event in e['events']]
    missing = []
    errors = []

    def read(addr):
        if addr not in mem:
            missing.append(addr)
            return 0
        return mem[addr]

    @LOAD
    def load(_ctx, addr):
        try:
            value = read(addr)
            result = C.c_uint8(value).value
            events.append(('load', addr, 1, value))
            return result
        except Exception as exc:
            if not errors:
                errors.append(exc)
            return 0

    state = GetterState(r['gp'], r['ra'], r['a0'], e['pc'])
    getter.argtypes = [C.POINTER(GetterState), LOAD, C.c_void_p]
    getter.restype = None
    getter(C.byref(state), load, None)
    if errors:
        raise errors[0]
    if missing:
        raise ValueError(f'unmapped memory read at 0x{missing[0]:08x}')
    regs = dict(r, gp=state.gp, ra=state.ra, a0=state.a0)
    out['getter'] = {'pc': state.pc, 'registers': regs, 'events': list(events), 'memory': mem}
    if next_branch is None:
        return out
    if state.pc != 0x12a14:
        raise ValueError('unexpected getter return')
    for name in ('a4', 'a5'):
        if name not in regs:
            raise ValueError(f'missing register {name} at next branch')

    @READ16
    def read16(_ctx, addr):
        try:
            value = read(addr) | (read((addr + 1) & MASK) << 8)
            result = C.c_uint16(value).value
            events.append(('read16', addr, value))
            return result
        except Exception as exc:
            if not errors:
                errors.append(exc)
            return 0

    ns = NextState(*(regs[n] for n in ('sp', 's0', 'ra', 'gp', 'a0', 'a4', 'a5')), state.pc)
    next_branch.argtypes = [C.POINTER(NextState), READ16, C.c_void_p]
    next_branch.restype = None
    next_branch(C.byref(ns), read16, None)
    if errors:
        raise errors[0]
    if missing:
        raise ValueError(f'unmapped memory read at 0x{missing[0]:08x}')
    final = dict(regs)
    final.update({n: getattr(ns, n) for n in ('sp', 's0', 'ra', 'gp', 'a0', 'a4', 'a5')})
    out['next'] = {'pc': ns.pc, 'registers': final, 'events': list(events), 'memory': mem}
    return out
