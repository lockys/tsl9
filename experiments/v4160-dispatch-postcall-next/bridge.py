"""Validated host wrapper for the independent compiled C projection."""
import ctypes as C
import model

U = C.c_uint32

def run(lib, image, r, mem, start, provider):
    image = bytes(image)
    model.validate(image)
    if not model.valid_regs(r) or start not in (0x14bb2, 0x14c78) or not callable(provider):
        raise ValueError('invalid input')
    a = (U*32)(*r); target = U(); link = U()
    if not lib.begin(a, start, C.byref(target), C.byref(link)):
        raise ValueError('begin')
    r[:] = a[:]
    events = [('call', target.value, link.value)]
    pc = provider(r, mem, target.value)
    if not model.valid_regs(r):
        raise ValueError('invalid provider registers')
    if pc is not None and (type(pc) is not int or not 0 <= pc <= model.MASK):
        raise ValueError('invalid provider PC')
    events.append(('return', pc))
    a = (U*32)(*r); out = U()
    if not lib.resume(a, link.value, pc is not None, pc or 0, C.byref(out)):
        raise ValueError('resume')
    r[:] = a[:]
    if pc == link.value:
        pc = out.value
        events.append(('call', pc, r[1]))
    return pc, events
