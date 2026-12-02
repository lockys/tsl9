"""Tiny bounded RV32 interpreter for the selected firmware path, not a full emulator."""
import proof

MASK = 0xffffffff

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def run(data, s0, s1, bed4, bed5):
    regs = [0] * 32
    regs[8], regs[9] = s0 & MASK, s1 & MASK
    memory = {0x2000bed4: bed4, 0x2000bed5: bed5}
    pc = 0xa7d2
    allowed = {0xa7d2, 0xa7d6, 0xa7da, 0xa7de, 0xa7e2, 0xa7e4, 0xa7e8,
               0xa7ec, 0xa7f0, 0xa84c, 0xa8a6, 0xa8aa, 0xa8ae, 0xa8b2,
               0xa8b6, 0xa8b8, 0xa8bc}
    for _ in range(20):
        if pc not in allowed:
            return None
        pos = pc - 0x8000
        h = int.from_bytes(data[pos:pos + 2], 'little')
        if h & 3 != 3:
            if h & 3 == 1 and h >> 13 == 2:  # C.LI
                rd = h >> 7 & 31
                regs[rd] = signed((h >> 2 & 31) | (h >> 12 & 1) << 5, 6) & MASK
                pc += 2
            elif h & 3 == 1 and h >> 13 == 6:  # C.BEQZ
                rs, target = proof.compressed_zero_branch(data, pc)
                pc = target if regs[rs] == 0 else pc + 2
            else:
                raise ValueError(f'unsupported compressed instruction at {pc:#x}')
        else:
            w = int.from_bytes(data[pos:pos + 4], 'little')
            opcode, rd, funct3 = w & 127, w >> 7 & 31, w >> 12 & 7
            rs1, rs2 = w >> 15 & 31, w >> 20 & 31
            imm = signed(w >> 20, 12)
            if opcode == 0x17:  # AUIPC
                regs[rd] = (pc + (w & 0xfffff000)) & MASK
                pc += 4
            elif opcode == 0x13 and funct3 in (0, 7):  # ADDI, ANDI
                regs[rd] = ((regs[rs1] + imm) if funct3 == 0 else (regs[rs1] & imm)) & MASK
                pc += 4
            elif opcode == 3 and funct3 == 4:  # LBU
                regs[rd] = memory[(regs[rs1] + imm) & MASK]
                pc += 4
            elif opcode == 0x63:  # BEQ, BGEU
                kind, left, right, target = proof.branch(data, pc)
                if kind not in (0, 7):
                    raise ValueError('unsupported branch')
                taken = regs[left] == regs[right] if kind == 0 else regs[left] >= regs[right]
                pc = target if taken else pc + 4
            elif opcode == 0x23 and funct3 == 0:  # SB
                simm = signed((w >> 25) << 5 | (w >> 7 & 31), 12)
                return ((regs[rs1] + simm) & MASK, regs[rs2] & 255)
            else:
                raise ValueError(f'unsupported instruction at {pc:#x}')
        regs[0] = 0
    raise ValueError('instruction limit exceeded')
