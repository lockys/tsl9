"""Bounded successful-access projection split at the indirect-call boundary.

The caller supplies a memory implementation with read32/write32; no alignment,
trap, concurrency or provider behavior is assumed. Arithmetic is RV32 modular.
"""
MASK = 0xffffffff


def enter(regs, memory):
    """Return state after successful JALR at the synthetic provider entry.

    Required registers must be present as unsigned 32-bit integers. Memory
    exceptions propagate; partial effects are not rolled back.
    """
    r = dict(regs)
    for name in ('sp', 'ra', 'a0', 'gp'):
        if type(r.get(name)) is not int or not 0 <= r[name] <= MASK:
            raise ValueError('invalid register: ' + name)
    r['a5'] = 0x40000
    r['a5'] = memory.read32((r['a5'] + 76) & MASK) & MASK
    r['sp'] = (r['sp'] - 16) & MASK
    memory.write32((r['sp'] + 12) & MASK, r['ra'] & MASK)
    r['a1'] = r['a0'] & MASK
    r['a2'] = 7
    r['a0'] = (r['gp'] + 220) & MASK
    target = r['a5'] & 0xfffffffe
    r['ra'] = 0xc78a
    return r, target


def resume(regs, memory):
    """Project continuation after an externally supplied successful return."""
    r = dict(regs)
    if type(r.get('sp')) is not int or not 0 <= r['sp'] <= MASK:
        raise ValueError('invalid register: sp')
    r['ra'] = memory.read32((r['sp'] + 12) & MASK) & MASK
    r['a0'] = 0x2000c290
    r['sp'] = (r['sp'] + 16) & MASK
    return r, 0xc6a8
