"""Bounded synthetic continuation through the external-call return, not a helper model."""
import reference_40068 as ref
import reference_deallocate_tail as tail

MASK = 0xffffffff
INSTRUCTIONS = {
    0x431fc: 'e78080f1', 0x43200: '0145', 0x43202: '23269420',
    0x43206: 'd1bf', 0x431da: 'b240', 0x431dc: '2244',
    0x431de: '9244', 0x431e0: '4101', 0x431e2: '8280',
}


def execute(raw, registers, memory, helper):
    """Return (registers, RAM, events, stop PC); helper(r, RAM, events, target).

    Helper returns exactly True for a synthetic return to 0x43200, or False
    for no return. It may mutate the shared state, including ra and sp.
    """
    raw = bytes(raw)
    r, m, events, pc = tail.execute(raw, registers, memory)
    if pc != 0x431fc:
        return r, m, events, pc

    def fetch(pc):
        b = bytes.fromhex(INSTRUCTIONS[pc])
        off = pc - ref.BASE
        if raw[off:off + len(b)] != b:
            raise ValueError('unknown instruction at %#x' % pc)
        return int.from_bytes(b, 'little')

    w = fetch(pc)
    # Decode rather than assuming a direct call; rs1 is read before rd is written.
    if (w & 0x7f, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31) != (0x67, 1, 0, 1):
        raise ValueError('unsupported JALR')
    imm = ref.sign(w >> 20, 12)
    target = ((r['ra'] + imm) & MASK) & ~1
    r['ra'] = (pc + 4) & MASK
    returned = helper(r, m, events, target)
    if returned is not True and returned is not False:
        raise ValueError('helper must explicitly return True or False')
    if any(not isinstance(k, int) or not 0 <= k <= MASK or
           not isinstance(v, int) or not 0 <= v <= 255 for k, v in m.items()):
        raise ValueError('invalid memory mapping')
    if any(not isinstance(v, int) for v in r.values()):
        raise ValueError('invalid register')
    for name in r:
        r[name] &= MASK
    if not returned:
        return r, m, events, target
    for name in ('sp', 's0', 's1'):
        if name not in r:
            raise ValueError('missing register: ' + name)

    def addresses(addr):
        a = [(addr + i) & MASK for i in range(4)]
        if any(x not in m for x in a):
            raise ValueError('unmapped word at %#x' % (addr & MASK))
        return a

    def load(addr):
        addr &= MASK
        value = sum(m[a] << (8*i) for i, a in enumerate(addresses(addr)))
        events.append(('load', addr, 4, value))
        return value

    def store(addr, value):
        addr &= MASK
        a = addresses(addr)
        for i, x in enumerate(a):
            m[x] = (value >> (8*i)) & 255
        events.append(('store', addr, 4, value & MASK))

    pc = 0x43200
    while True:
        fetch(pc)
        if pc == 0x431e2:
            return r, m, events, pc
        if pc == 0x43200:
            r['a0'] = 0
            pc = 0x43202
        elif pc == 0x43202:
            store(r['s0'] + 0x20c, r['s1'])
            pc = 0x43206
        elif pc == 0x43206:
            pc = 0x431da
        elif pc == 0x431da:
            r['ra'] = load(r['sp'] + 12)
            pc = 0x431dc
        elif pc == 0x431dc:
            r['s0'] = load(r['sp'] + 8)
            pc = 0x431de
        elif pc == 0x431de:
            r['s1'] = load(r['sp'] + 4)
            pc = 0x431e0
        elif pc == 0x431e0:
            r['sp'] = (r['sp'] + 16) & MASK
            pc = 0x431e2
