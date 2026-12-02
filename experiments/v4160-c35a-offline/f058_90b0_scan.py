"""Manual handoff of the bounded caller and existing 90b0/9110 decoders."""
import importlib.util
from pathlib import Path
import f058_callback_composition as composition
import writer_f058_projection as prefix
from writer_projection import MASK, Fault

_path = Path(__file__).resolve().parent.parent / 'v4160-callback-table-90b0' / 'test_scan.py'
_spec = importlib.util.spec_from_file_location('scan_90b0_model', _path)
scan = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(scan)
entry = scan.entry


def code_from_bin(raw):
    entry.verify(raw)
    scan.verify(raw)
    return composition.code_from_bin(raw)


class ScanFault(Exception):
    """Fault inside the old decoders: RAM and access log, not a register snapshot."""
    def __init__(self, pc, mem, events):
        super().__init__('scan access')
        self.pc, self.mem, self.events = pc, dict(mem), tuple(events)


def execute(code, initial, memory, deny_read=(), deny_write=()):
    if len(initial) != 32 or any(not isinstance(v, int) or not 0 <= v <= MASK for v in initial):
        raise ValueError('expected 32 RV32 registers')
    pc, regs, mem, events, trace = prefix.execute(code, initial, memory, deny_read, deny_write)
    if pc != 0xf098:
        return ('other-edge', pc, regs, mem, events, trace)
    if composition.jal(code[pc], pc) != (1, 0x90b0):
        raise ValueError('unexpected JAL')
    r = list(regs); r[1] = 0xf09c
    trace += (pc,)
    log = list(events)
    old_read, old_write = entry.read, entry.write
    phase = 'entry'
    count = 0
    def access(kind, ram, addr, value=None):
        nonlocal count
        addr &= MASK
        if phase == 'entry':
            at = (0x90ba, 0x90bc, 0x90be, 0x90c6)[count]
        else:
            at = 0x90c6 if count < 14 else (0x9118, 0x911a, 0x911c)[count - 14]
        count += 1
        ev = (kind, at, addr, 4) + ((value & MASK,) if kind == 'write' else ())
        log.append(ev)
        denied = deny_read if kind == 'read' else deny_write
        if any((addr+i)&MASK not in ram or (addr+i)&MASK in denied for i in range(4)):
            raise ScanFault(at, ram, log)
        if kind == 'read': return old_read(ram, addr)
        old_write(ram, addr, value)
    def read(ram, addr): return access('read', ram, addr)
    def write(ram, addr, value): return access('write', ram, addr, value)
    # The legacy decoders have no memory-fault API. Temporarily instrument their
    # shared access functions; this adapter is therefore not reentrant/thread-safe.
    entry.read, entry.write = read, write
    try:
        state, mem, _ = entry.decode(entry.CODE, r[2], r[1], r[8], r[9], r[10], mem)
        if state[0] == scan.START:
            phase = 'scan'; count = 0
            state, mem, _ = scan.decode(scan.CODE, state, mem)
    finally:
        entry.read, entry.write = old_read, old_write
    return ('scan-boundary', state, mem, tuple(log), trace)
