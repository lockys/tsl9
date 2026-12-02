"""Local 90cc prefix plus the single compressed indirect call; never run its target."""
import scan_match_prefix as prefix

PC = 0x90de
MASK = prefix.MASK


def code_from_bin(raw):
    return prefix.code_from_bin(raw)


def decode_call(data):
    if not isinstance(data, bytes) or len(data) != 2:
        raise ValueError('call encoding')
    insn = int.from_bytes(data, 'little')
    # C.JALR: quadrant 2, funct4 1001, rs2=0, rs1!=0.
    rs1 = (insn >> 7) & 31
    if insn & 3 != 2 or insn >> 12 != 9 or (insn >> 2) & 31 or not rs1:
        raise ValueError('not c.jalr')
    return rs1


def execute(code, initial, memory, deny_read=(), _mutant=None):
    result = prefix.execute(code, initial, memory, deny_read)
    pc, regs, mem, events, trace = result
    if pc != PC:
        return result
    try:
        rs1 = decode_call(code.get(PC))
        if code[PC] != bytes.fromhex(prefix.CODE[PC]) or rs1 != 15:
            raise ValueError('instruction identity')
    except ValueError:
        raise prefix.Fault('instruction', pc, regs, mem, events, trace)
    r = list(regs)
    target = r[rs1]
    if _mutant == 'wrong_source': target = r[10]
    if _mutant != 'no_clear': target &= ~1
    r[1] = (pc + (4 if _mutant == 'link4' else 2)) & MASK
    if _mutant == 'clobber_a0': r[10] = 0
    return target, tuple(r), mem, events, trace + (pc,)
