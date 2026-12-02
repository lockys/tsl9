"""Synthetic execution of the reference candidate's 24-byte prefix only."""
import reference_40068 as ref

MASK = 0xffffffff
START, END = 0x431ba, 0x431d2
# Independent, address-specific allowlist: never derive execution semantics from ROWS.
INSTRUCTIONS = ((0x431ba, '4111'), (0x431bc, '22c4'),
                (0x431be, '26c2'), (0x431c0, '37440240'),
                (0x431c4, '06c6'), (0x431c6, '8324c420'),
                (0x431ca, '23260420'), (0x431ce, '0f100000'))


def execute(raw, registers, memory):
    """Return (register copy, memory copy, events, stop PC); inputs stay unchanged.

    Memory maps each 32-bit byte address to an integer byte. All four bytes must
    exist before a word access; failure raises ValueError, with no result.
    """
    raw = bytes(raw)  # Identity and instruction fetches use the same immutable snapshot.
    ref.inspect(raw)  # Full carrier identity and ledger, before any execution.
    r = {name: value & MASK for name, value in registers.items()}
    for name in ('sp', 's0', 's1', 'ra'):
        if name not in r:
            raise ValueError('missing register: ' + name)
    m = dict(memory)
    if any(not isinstance(k, int) or not 0 <= k <= MASK or
           not isinstance(v, int) or not 0 <= v <= 255 for k, v in m.items()):
        raise ValueError('invalid memory mapping')
    events = []

    def addresses(addr):
        result = [(addr + i) & MASK for i in range(4)]
        if any(a not in m for a in result):
            raise ValueError('unmapped word at %#x' % (addr & MASK))
        return result

    def store(addr, value):
        addr &= MASK
        addrs = addresses(addr)
        for i, a in enumerate(addrs):
            m[a] = (value >> (8 * i)) & 255
        events.append(('store', addr, 4, value & MASK))

    def load(addr):
        addr &= MASK
        value = sum(m[a] << (8 * i) for i, a in enumerate(addresses(addr)))
        events.append(('load', addr, 4, value))
        return value

    pc = START
    for expected_pc, encoded in INSTRUCTIONS:
        insn = bytes.fromhex(encoded)
        offset = pc - ref.BASE
        if pc != expected_pc or raw[offset:offset + len(insn)] != insn:
            raise ValueError('unknown instruction at %#x' % pc)
        if pc == 0x431ba:
            r['sp'] = (r['sp'] - 16) & MASK
        elif pc == 0x431bc:
            store(r['sp'] + 8, r['s0'])
        elif pc == 0x431be:
            store(r['sp'] + 4, r['s1'])
        elif pc == 0x431c0:
            r['s0'] = 0x40024000
        elif pc == 0x431c4:
            store(r['sp'] + 12, r['ra'])
        elif pc == 0x431c6:
            r['s1'] = load(r['s0'] + 0x20c)
        elif pc == 0x431ca:
            store(r['s0'] + 0x20c, 0)
        elif pc == 0x431ce:
            events.append(('fence.i',))
        else:
            raise ValueError('unknown instruction at %#x' % pc)
        pc += len(insn)
    if pc != END:
        raise ValueError('invalid prefix end')
    return r, m, events, pc
