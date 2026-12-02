"""Synthetic prefix plus bounded continuation; neither RET nor JALR executes."""
import reference_40068 as ref
import reference_deallocate_prefix as prefix

MASK = 0xffffffff
INSTRUCTIONS = {
    0x431d2: '09e9', 0x431d4: '23269420', 0x431d8: '1545',
    0x431da: 'b240', 0x431dc: '2244', 0x431de: '9244',
    0x431e0: '4101', 0x431e2: '8280', 0x431e4: '0347e5ff',
    0x431e8: '9307f00f', 0x431ec: '6306f700',
    0x431f0: '23269420', 0x431f4: '1145', 0x431f6: 'd5b7',
    0x431f8: '97d0fb1f', 0x431fc: 'e78080f1',
}


def execute(raw, registers, memory):
    """Return (registers, memory, ordered events, stop PC), using copies.

    At 0x431fc the pending JALR target is (ra-232)&~1; at 0x431e2
    the pending RET target is ra&~1. Neither transfer has occurred.
    """
    raw = bytes(raw)
    r, m, events, pc = prefix.execute(raw, registers, memory)
    if 'a0' not in r:
        raise ValueError('missing register: a0')

    def addresses(addr, size):
        addr &= MASK
        result = [(addr + i) & MASK for i in range(size)]
        if any(a not in m for a in result):
            raise ValueError('unmapped access at %#x' % addr)
        return result

    def load(addr, size):
        addr &= MASK
        value = sum(m[a] << (8 * i) for i, a in enumerate(addresses(addr, size)))
        events.append(('load', addr, size, value))
        return value

    def store(addr, value):
        addr &= MASK
        addrs = addresses(addr, 4)
        for i, a in enumerate(addrs):
            m[a] = (value >> (8 * i)) & 255
        events.append(('store', addr, 4, value & MASK))

    while True:
        encoded = INSTRUCTIONS.get(pc)
        if encoded is None:
            raise ValueError('unknown instruction at %#x' % pc)
        insn = bytes.fromhex(encoded)
        off = pc - ref.BASE
        if raw[off:off + len(insn)] != insn:
            raise ValueError('unknown instruction at %#x' % pc)
        if pc in (0x431e2, 0x431fc):
            return r, m, events, pc
        next_pc = pc + len(insn)
        if pc == 0x431d2:
            if r['a0'] != 0:
                next_pc = 0x431e4
        elif pc in (0x431d4, 0x431f0):
            store(r['s0'] + 0x20c, r['s1'])
        elif pc == 0x431d8:
            r['a0'] = 5
        elif pc == 0x431da:
            r['ra'] = load(r['sp'] + 12, 4)
        elif pc == 0x431dc:
            r['s0'] = load(r['sp'] + 8, 4)
        elif pc == 0x431de:
            r['s1'] = load(r['sp'] + 4, 4)
        elif pc == 0x431e0:
            r['sp'] = (r['sp'] + 16) & MASK
        elif pc == 0x431e4:
            r['a4'] = load(r['a0'] - 2, 1)
        elif pc == 0x431e8:
            r['a5'] = 255
        elif pc == 0x431ec:
            if r['a4'] == r['a5']:
                next_pc = 0x431f8
        elif pc == 0x431f4:
            r['a0'] = 4
        elif pc == 0x431f6:
            next_pc = 0x431da
        elif pc == 0x431f8:
            r['ra'] = (pc + 0x1ffbd000) & MASK
        else:
            raise ValueError('unknown instruction at %#x' % pc)
        pc = next_pc
