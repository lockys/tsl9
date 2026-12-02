"""Finite offline model of the pinned RV32 instruction sequence, not a general emulator."""
from hashlib import sha256
from pathlib import Path

IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DIGEST = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
# Pinned instruction boundaries and encodings, not semantic dispatch.
OPS = {
 0x17b92:'83c7a117', 0x17b96:'85e7', 0x17b98:'4111', 0x17b9a:'8146',
 0x17b9c:'13064006', 0x17ba0:'8145', 0x17ba2:'17050000',
 0x17ba6:'1305e5af', 0x17baa:'06c6', 0x17bac:'a38c0116',
 0x17bb0:'ef104fd7', 0x17bb4:'b240', 0x17bb6:'03c5a117',
 0x17bba:'4101', 0x17bbc:'8280', 0x17bbe:'03c5a117', 0x17bc2:'8280'}

class MissingRead(Exception):
    pass

class Machine:
    def __init__(self, regs, memory):
        self.r = [x & MASK for x in regs]
        if len(self.r) != 32 or self.r[0] != 0:
            raise ValueError('expected 32 registers with x0=0')
        self.mem = dict(memory)
        self.events = []
        self.pc = 0x17b92

    def read(self, addr, size):
        result = 0
        for i in range(size):
            a = (addr + i) & MASK
            if a not in self.mem:
                self.events.append(('missing', a))
                raise MissingRead(hex(a))
            result |= self.mem[a] << (8*i)
        self.events.append(('read', addr & MASK, size, result))
        return result

    def write(self, addr, value, size):
        for i in range(size):
            a = (addr + i) & MASK
            self.mem[a] = (value >> (8*i)) & 255
            self.events.append(('write', a, self.mem[a]))

    def run(self, provider):
        image = IMAGE.read_bytes()
        if sha256(image).hexdigest() != DIGEST:
            raise ValueError('image SHA256 mismatch')
        r = self.r
        while True:
            pc = self.pc
            enc = OPS.get(pc)
            if enc is None:
                return pc
            b = bytes.fromhex(enc)
            if image[pc-0x8000:pc-0x8000+len(b)] != b:
                raise ValueError('instruction mismatch at ' + hex(pc))
            self.pc = (pc + len(b)) & MASK
            ins = int.from_bytes(b, 'little')
            def signed(value, bits):
                return value - (1 << bits) if value & (1 << (bits - 1)) else value
            def put(reg, value):
                if reg:
                    r[reg] = value & MASK
            if len(b) == 2:
                funct, quadrant = ins >> 13, ins & 3
                rd = (ins >> 7) & 31
                imm = signed(((ins >> 2) & 31) | ((ins >> 7) & 32), 6)
                if quadrant == 1 and funct == 0:  # c.addi
                    put(rd, r[rd] + imm)
                elif quadrant == 1 and funct == 2:  # c.li
                    put(rd, imm)
                elif quadrant == 1 and funct == 7:  # c.bnez
                    off = (((ins >> 12) & 1) << 8 | ((ins >> 10) & 3) << 3 |
                           ((ins >> 5) & 3) << 6 | ((ins >> 3) & 3) << 1 |
                           ((ins >> 2) & 1) << 5)
                    if r[8 + ((ins >> 7) & 7)]:
                        self.pc = (pc + signed(off, 9)) & MASK
                elif quadrant == 2 and funct == 6:  # c.swsp
                    off = ((ins >> 9) & 15) << 2 | ((ins >> 7) & 3) << 6
                    self.write((r[2] + off) & MASK, r[(ins >> 2) & 31], 4)
                elif quadrant == 2 and funct == 2:  # c.lwsp
                    off = ((ins >> 12) & 1) << 5 | ((ins >> 4) & 7) << 2 | ((ins >> 2) & 3) << 6
                    put(rd, self.read((r[2] + off) & MASK, 4))
                elif quadrant == 2 and funct == 4 and (ins & 0x107f) == 2 and rd:
                    self.pc = r[rd] & ~1  # c.jr
                    self.events.append(('return', self.pc))
                    return self.pc
                else:
                    raise ValueError('unsupported compressed instruction at ' + hex(pc))
            else:
                opcode, rd, funct = ins & 127, (ins >> 7) & 31, (ins >> 12) & 7
                rs1, rs2 = (ins >> 15) & 31, (ins >> 20) & 31
                imm = signed(ins >> 20, 12)
                if opcode == 3 and funct == 4:  # lbu
                    put(rd, self.read((r[rs1] + imm) & MASK, 1))
                elif opcode == 0x13 and funct == 0:  # addi
                    put(rd, r[rs1] + imm)
                elif opcode == 0x17:  # auipc
                    put(rd, pc + (ins & 0xfffff000))
                elif opcode == 0x23 and funct == 0:  # sb
                    off = signed(((ins >> 25) << 5) | ((ins >> 7) & 31), 12)
                    self.write((r[rs1] + off) & MASK, r[rs2], 1)
                elif opcode == 0x6f:  # jal; external provider models its target
                    off = (((ins >> 31) & 1) << 20 | ((ins >> 21) & 1023) << 1 |
                           ((ins >> 20) & 1) << 11 | ((ins >> 12) & 255) << 12)
                    target = (pc + signed(off, 21)) & MASK
                    put(rd, self.pc)
                    self.events.append(('call', target, self.pc))
                    dest = provider(self)
                    r[0] = 0
                    if dest != 0x17bb4:
                        self.pc = dest
                        return dest
                    self.pc = dest
                else:
                    raise ValueError('unsupported instruction at ' + hex(pc))
