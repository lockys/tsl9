"""Offline composition of the response model and the actual C entry function."""
import ctypes as C
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('queue_response', ROOT / 'experiments/v4160-queue-response-12d4c-next/model.py')
response = importlib.util.module_from_spec(spec)
_previous_bytecode = sys.dont_write_bytecode
try:
    sys.dont_write_bytecode = True
    spec.loader.exec_module(response)
finally:
    sys.dont_write_bytecode = _previous_bytecode
MASK = 0xffffffff


class State(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in ('sp', 's0', 'ra', 'a0', 'pc')]


STORE = C.CFUNCTYPE(None, C.c_void_p, C.c_uint32, C.c_uint32, C.c_uint32)


def compose(image, registers, memory, provider, entry):
    """Use the pinned response model; stores map bytes, while missing reads fail.

    Returned response memory is the single map used by the C store callback.
    The response model makes its own copy of the caller's initial map.
    """
    result = response.run(image, registers, memory, provider)
    if result['pc'] == 0x12cee:
        return {'response': result, 'entry': None}
    if result['pc'] != 0x12a08:
        raise ValueError('unexpected response exit')
    r, mem = result['registers'], result['memory']
    if 's0' not in r:
        raise ValueError('missing register s0 at entry')
    state = State(r['sp'], r['s0'], r['ra'], r['a0'], result['pc'])
    pre_entry_memory = mem.copy()
    events = []
    errors = []

    @STORE
    def store(_ctx, addr, width, value):
        if errors:
            return
        try:
            events.append((addr, width, value))
            for i in range(width):
                mem[(addr + i) & MASK] = (value >> (8 * i)) & 255
        except Exception as exc:
            errors.append(exc)

    entry.argtypes = [C.POINTER(State), STORE, C.c_void_p]
    entry.restype = None
    entry(C.byref(state), store, None)
    if errors:
        raise errors[0]
    output = dict(r)
    output.update({name: getattr(state, name) for name in ('sp', 's0', 'ra', 'a0')})
    return {'response': result, 'entry': {'pc': state.pc, 'registers': output, 'events': events,
                                          'pre_entry_memory': pre_entry_memory, 'memory': mem}}
