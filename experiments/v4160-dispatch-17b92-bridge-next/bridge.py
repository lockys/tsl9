"""Bounded synthetic composition; no device execution."""
import ctypes as C
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

call = load('call_boundary', 'experiments/v4160-dispatch-call-provider-next/model.py')
tail = load('tail', 'experiments/v4160-17b92-tail-next/model.py')
READ = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_uint32, C.POINTER(C.c_uint8))
U = C.c_uint32

def run(image, regs, memory, callback, library, machine_class=tail.Machine):
    """Mutate regs/memory; return (outcome, synthetic PC, ordered events).

    Missing reads return an error outcome and preserve partial effects. Callback
    exceptions propagate after syncing tail state; no rollback is performed.
    """
    events = []
    machine = machine_class(regs, memory)
    machine.mem = memory
    machine.events = events
    class ProviderError(Exception):
        pass
    def invoke_callback(m):
        try:
            return callback(m)
        except Exception as exc:
            raise ProviderError() from exc
    def provider(r, mem, target):
        machine.r = r
        events.append(('enter', target))
        return machine.run(invoke_callback)
    try:
        pc = call.run(image, regs, memory, provider)
    except ProviderError as exc:
        raise exc.__cause__
    except tail.MissingRead as exc:
        return ('missing', str(exc)), machine.pc, events
    if pc != call.LINK:
        return ('stop', pc), pc, events
    cregs = (U * 32)(*regs)
    cpc = U(pc)
    errors = []
    @READ
    def read(_, address, out):
        try:
            out[0] = machine.read(address, 1)
            return 1
        except BaseException as exc:
            errors.append(exc)
            return 0
    library.dispatch.argtypes = [C.POINTER(U), C.POINTER(U), READ, C.c_void_p]
    library.dispatch.restype = C.c_int
    ok = library.dispatch(cregs, C.byref(cpc), read, None)
    regs[:] = cregs[:]
    if errors:
        if isinstance(errors[0], tail.MissingRead):
            return ('missing', str(errors[0])), cpc.value, events
        raise errors[0]
    if not ok:
        raise RuntimeError('dispatch failed')
    return ('return', cpc.value), cpc.value, events
