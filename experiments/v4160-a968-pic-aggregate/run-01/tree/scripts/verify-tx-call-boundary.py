#!/usr/bin/env python3
"""Offline pinned TX execution up to (but excluding) the first indirect call."""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('guard', ROOT / 'scripts/verify-tx-guard-execution.py')
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
MASK = 0xffffffff
# PC-specific encodings prevent accepting an instruction in an unintended location.
OPS = {
    0x8a56:'9307f040', 0x8a5a:'63e9d710', 0x8a5e:'0111',
    0x8a60:'22cc', 0x8a62:'26ca', 0x8a64:'4ac8', 0x8a66:'4ec6',
    0x8a68:'06ce', 0x8a6a:'03d76109', 0x8a6e:'2a89', 0x8a70:'3684',
    0x8a72:'b284', 0x8a74:'ae89', 0x8a76:'6310a702', 0x8a7a:'c167',
    0x8a7c:'f917', 0x8a82:'b7070400', 0x8a86:'83a7c713',
    0x8a8a:'93850108', 0x8a8e:'8297', 0x8a96:'83d7a109',
    0x8a9a:'63922703', 0x8a9e:'c167', 0x8aa0:'f917',
    0x8aa2:'630ef900', 0x8aa6:'b7070400', 0x8aaa:'83a7c713',
    0x8aae:'93850108', 0x8ab2:'4a85', 0x8ab4:'8297',
}


def execute_upper(insn, regs, pc):
    """Execute RV32 LUI, AUIPC, or legal C.LUI using the actual instruction PC."""
    word = int.from_bytes(insn, 'little')
    if len(insn) == 4 and word & 0x7f in (0x37, 0x17):
        rd = (word >> 7) & 31
        value = (word & 0xfffff000) + (pc if word & 0x7f == 0x17 else 0)
    elif len(insn) == 2 and word & 0xe003 == 0x6001:
        rd = (word >> 7) & 31
        imm = ((word >> 2) & 31) | ((word >> 7) & 32)
        if rd in (0, 2) or imm == 0:
            raise ValueError('unsupported upper instruction')
        value = (imm - 64 if imm & 32 else imm) << 12
    else:
        raise ValueError('unsupported upper instruction')
    if rd: regs[rd] = value & MASK
    regs[0] = 0


def execute_c_addi(insn, regs):
    """Execute C.ADDI or C.ADDI16SP, rejecting hints and reserved forms."""
    if len(insn) != 2:
        raise ValueError('unsupported compressed add immediate')
    word = int.from_bytes(insn, 'little')
    rd = (word >> 7) & 31
    if word & 0xe003 == 0x0001:
        imm = ((word >> 2) & 31) | ((word >> 7) & 32)
        if rd == 0 or imm == 0:
            raise ValueError('unsupported compressed add immediate')
        imm = imm - 64 if imm & 32 else imm
    elif word & 0xe003 == 0x6001 and rd == 2:
        imm = (((word >> 12) & 1) << 9 | ((word >> 6) & 1) << 4 |
               ((word >> 5) & 1) << 6 | ((word >> 3) & 3) << 7 |
               ((word >> 2) & 1) << 5)
        if imm == 0:
            raise ValueError('unsupported compressed add immediate')
        imm = imm - 1024 if imm & 512 else imm
    else:
        raise ValueError('unsupported compressed add immediate')
    regs[rd] = (regs[rd] + imm) & MASK
    regs[0] = 0


def execute_c_li(insn, regs):
    """Execute RV32 C.LI; reject other encodings and the rd=x0 hint."""
    if len(insn) != 2:
        raise ValueError('unsupported C.LI encoding')
    word = int.from_bytes(insn, 'little')
    rd = (word >> 7) & 31
    if word & 0xe003 != 0x4001 or rd == 0:
        raise ValueError('unsupported C.LI encoding')
    imm = ((word >> 2) & 31) | ((word >> 7) & 32)
    regs[rd] = (imm - 64 if imm & 32 else imm) & MASK


def execute_c_shift(insn, regs):
    """Execute RV32 C.SLLI/C.SRLI, excluding reserved and hint forms."""
    if len(insn) != 2:
        raise ValueError('unsupported compressed shift')
    word = int.from_bytes(insn, 'little')
    shamt = (word >> 2) & 31
    if word & 0xf003 == 0x0002:  # C.SLLI
        rd = (word >> 7) & 31
        left = True
    elif word & 0xfc03 == 0x8001:  # C.SRLI
        rd = 8 + ((word >> 7) & 7)
        left = False
    else:
        raise ValueError('unsupported compressed shift')
    if not rd or not shamt:
        raise ValueError('unsupported compressed shift')
    value = regs[rd] & MASK
    regs[rd] = ((value << shamt) if left else (value >> shamt)) & MASK
    regs[0] = 0


def execute_c_mv(insn, regs):
    """Execute RV32 C.MV, excluding hints and C.JR/reserved encodings."""
    if len(insn) != 2:
        raise ValueError('unsupported C.MV encoding')
    word = int.from_bytes(insn, 'little')
    rd, rs2 = (word >> 7) & 31, (word >> 2) & 31
    if word & 0xf003 != 0x8002 or rd == 0 or rs2 == 0:
        raise ValueError('unsupported C.MV encoding')
    regs[rd] = regs[rs2] & MASK
    regs[0] = 0


def execute_c_add(insn, regs):
    """Execute RV32 C.ADD, rejecting hints and control-transfer encodings."""
    if len(insn) != 2:
        raise ValueError('unsupported C.ADD encoding')
    word = int.from_bytes(insn, 'little')
    rd, rs2 = (word >> 7) & 31, (word >> 2) & 31
    if word & 0xf003 != 0x9002 or rd == 0 or rs2 == 0:
        raise ValueError('unsupported C.ADD encoding')
    regs[rd] = (regs[rd] + regs[rs2]) & MASK
    regs[0] = 0


def execute_r_add(insn, regs):
    """Execute RV32 ADD using encoded operands; reject all other R-type forms."""
    if len(insn) != 4:
        raise ValueError('unsupported R-type ADD')
    word = int.from_bytes(insn, 'little')
    if word & 0xfe00707f != 0x33:
        raise ValueError('unsupported R-type ADD')
    rd, rs1, rs2 = (word >> 7) & 31, (word >> 15) & 31, (word >> 20) & 31
    value = ((0 if rs1 == 0 else regs[rs1]) + (0 if rs2 == 0 else regs[rs2])) & MASK
    if rd:
        regs[rd] = value
    regs[0] = 0


def execute_imm_logic_shift(insn, r):
    """Execute RV32 ANDI, XORI and immediate shifts, rejecting reserved encodings."""
    if len(insn) != 4:
        raise ValueError('unsupported immediate instruction')
    word = int.from_bytes(insn, 'little')
    funct3, upper = (word >> 12) & 7, word >> 25
    rd, rs1 = (word >> 7) & 31, (word >> 15) & 31
    a = (r[rs1] if rs1 else 0) & MASK
    imm = word >> 20
    signed_imm = imm - 4096 if imm & 0x800 else imm
    if word & 0x7f != 0x13:
        raise ValueError('unsupported immediate instruction')
    if funct3 == 7:
        value = a & signed_imm
    elif funct3 == 4:
        value = a ^ signed_imm
    elif funct3 == 1 and upper == 0:
        value = a << (imm & 31)
    elif funct3 == 5 and upper in (0, 0x20):
        value = (a - (1 << 32) if upper == 0x20 and a & 0x80000000 else a) >> (imm & 31)
    else:
        raise ValueError('unsupported immediate instruction')
    if rd: r[rd] = value & MASK
    r[0] = 0


def execute_mul_addi(insn, r):
    """Execute only RV32 MUL or ADDI; independent of the caller's PC gate."""
    if len(insn) != 4:
        raise ValueError('unsupported arithmetic instruction')
    word = int.from_bytes(insn, 'little')
    opcode, funct3 = word & 0x7f, (word >> 12) & 7
    rd, rs1 = (word >> 7) & 31, (word >> 15) & 31
    a = r[rs1] if rs1 else 0
    if opcode == 0x33 and funct3 == 0 and word >> 25 == 1:
        rs2 = (word >> 20) & 31
        value = a * (r[rs2] if rs2 else 0)
    elif opcode == 0x13 and funct3 == 0:
        imm = word >> 20
        value = a + (imm - 4096 if imm & 0x800 else imm)
    else:
        raise ValueError('unsupported arithmetic instruction')
    if rd:
        r[rd] = value & MASK
    r[0] = 0


def execute_branch(insn, regs, pc):
    """Decode RV32 B-type branches; the caller retains the PC/byte allowlist."""
    if len(insn) != 4:
        raise ValueError('unsupported branch instruction')
    word = int.from_bytes(insn, 'little')
    funct3 = (word >> 12) & 7
    if word & 0x7f != 0x63 or funct3 not in (0, 1, 4, 5, 6, 7):
        raise ValueError('unsupported branch instruction')
    rs1, rs2 = (word >> 15) & 31, (word >> 20) & 31
    a, b = (regs[rs1] if rs1 else 0), (regs[rs2] if rs2 else 0)
    signed = lambda x: x - 0x100000000 if x & 0x80000000 else x
    taken = {0: a == b, 1: a != b, 4: signed(a) < signed(b),
             5: signed(a) >= signed(b), 6: a < b, 7: a >= b}[funct3]
    imm = (((word >> 31) & 1) << 12 | ((word >> 7) & 1) << 11 |
           ((word >> 25) & 63) << 5 | ((word >> 8) & 15) << 1)
    if imm & 0x1000:
        imm -= 0x2000
    return (pc + (imm if taken else 4)) & MASK


def compressed_target(insn, regs, pc):
    """Decode C.J, C.BEQZ/BNEZ and C.JR/JALR without changing registers."""
    if len(insn) != 2:
        raise ValueError('unsupported compressed control flow')
    w = int.from_bytes(insn, 'little')
    kind = w & 0xe003
    if kind == 0xa001:  # C.J: imm[11|4|9:8|10|6|7|3:1|5]
        imm = (((w >> 12) & 1) << 11 | ((w >> 11) & 1) << 4 |
               ((w >> 9) & 3) << 8 | ((w >> 8) & 1) << 10 |
               ((w >> 7) & 1) << 6 | ((w >> 6) & 1) << 7 |
               ((w >> 3) & 7) << 1 | ((w >> 2) & 1) << 5)
        return (pc + (imm - 4096 if imm & 2048 else imm)) & MASK
    if kind in (0xc001, 0xe001):
        imm = (((w >> 12) & 1) << 8 | ((w >> 10) & 3) << 3 |
               ((w >> 5) & 3) << 6 | ((w >> 3) & 3) << 1 |
               ((w >> 2) & 1) << 5)
        taken = (regs[8 + ((w >> 7) & 7)] == 0) == (kind == 0xc001)
        return (pc + ((imm - 512 if imm & 256 else imm) if taken else 2)) & MASK
    if w & 0xe07f == 0x8002 and (w >> 7) & 31:
        return regs[(w >> 7) & 31] & MASK & ~1
    raise ValueError('unsupported compressed control flow')


def execute_indirect(insn, regs, pc):
    """Execute C.JR/C.JALR register semantics, without executing the target."""
    if len(insn) != 2:
        raise ValueError('unsupported indirect instruction')
    word = int.from_bytes(insn, 'little')
    rs1 = (word >> 7) & 31
    if word & 0xe07f != 0x8002 or not rs1:
        raise ValueError('unsupported indirect instruction')
    target = regs[rs1] & MASK & ~1
    if word & 0x1000:
        regs[1] = (pc + 2) & MASK
    regs[0] = 0
    return target


def execute_load(insn, regs, access):
    """Decode RV32 loads and C.LWSP; caller gates PC and instruction bytes."""
    word = int.from_bytes(insn, 'little')
    if len(insn) == 4 and word & 0x7f == 0x03:
        funct3 = (word >> 12) & 7
        if funct3 not in (0, 1, 2, 4, 5):
            raise ValueError('unsupported load instruction')
        rd, base = (word >> 7) & 31, (word >> 15) & 31
        imm = word >> 20
        imm = imm - 4096 if imm & 0x800 else imm
        size = 1 << (funct3 & 3)
        signed = funct3 in (0, 1)
    elif len(insn) == 2 and word & 0xe003 == 0x4002:
        rd, base = (word >> 7) & 31, 2
        if not rd:
            raise ValueError('unsupported load instruction')
        imm = ((word >> 12) & 1) << 5 | ((word >> 4) & 7) << 2 | ((word >> 2) & 3) << 6
        size, signed = 4, False
    else:
        raise ValueError('unsupported load instruction')
    value = access(((regs[base] if base else 0) + imm) & MASK, size)
    if signed and value & (1 << (size * 8 - 1)):
        value -= 1 << (size * 8)
    if rd:
        regs[rd] = value & MASK
    regs[0] = 0


def execute_store(insn, regs, access):
    """Execute the model's RV32 byte/halfword/word stores; caller gates PC/bytes."""
    word = int.from_bytes(insn, 'little')
    if len(insn) == 2 and word & 0xe003 == 0xc002:  # C.SWSP
        src = (word >> 2) & 31
        imm = ((word >> 9) & 15) << 2 | ((word >> 7) & 3) << 6
        access((regs[2] + imm) & MASK, 4, regs[src] if src else 0)
        return
    if len(insn) != 4:
        raise ValueError('unsupported store instruction')
    funct3 = (word >> 12) & 7
    if word & 0x7f != 0x23 or funct3 not in (0, 1, 2):
        raise ValueError('unsupported store instruction')
    base, src = (word >> 15) & 31, (word >> 20) & 31
    imm = ((word >> 25) << 5) | ((word >> 7) & 31)
    imm = imm - 4096 if imm & 0x800 else imm
    size = 1 << funct3
    address = ((regs[base] if base else 0) + imm) & MASK
    value = (regs[src] if src else 0) & ((1 << (size * 8)) - 1)
    access(address, size, value)


def execute_pack_op(pc, insn, r, physical_pc=None):
    """Execute the pinned arithmetic prefix; reject any other encoding or PC."""
    ops = {0x8ace: '93076042', 0x8ad2: 'b307f602',
           0x8ad6: '97260020', 0x8ada: '9386666b',
           0x8ade: '6177', 0x8ae0: '134757f5',
           0x8ae4: '9375f40f', 0x8ae8: '9907', 0x8aea: 'b697'}
    if pc not in ops or (insn != bytes.fromhex(ops[pc]) and
                         not (pc == 0x8ad2 and insn == bytes.fromhex('b387c702'))):
        raise ValueError('unsupported pack instruction')
    if pc in (0x8ace, 0x8ad2, 0x8ada): execute_mul_addi(insn, r)
    elif pc in (0x8ad6, 0x8ade): execute_upper(insn, r, pc if physical_pc is None else physical_pc)
    elif pc in (0x8ae0, 0x8ae4): execute_imm_logic_shift(insn, r)
    elif pc == 0x8ae8: execute_c_addi(insn, r)
    elif pc == 0x8aea: execute_c_add(insn, r)


def execute(code, regs, memory, limit=20000, stub=None, fetch_trace=None):
    """Interpret pinned bytes; unmapped memory fails and opaque targets never execute.

    Boundary labels opaque_call, opaque_tail and opaque_return describe stops,
    not inferred target identities or ABI. An optional opaque stub supplies only
    the explicitly specified x10 result and memory writes, then resumes locally;
    it does not model the target's implementation or other ABI effects.
    """
    if len(code) != 280 or len(regs) != 32 or not isinstance(limit, int) or limit < 1:
        raise ValueError('invalid input')
    if any(not isinstance(v, int) or not 0 <= v <= MASK for v in regs):
        raise ValueError('invalid register')
    if len(memory) > 4096 or any(not isinstance(a, int) or not 0 <= a <= MASK or
                                 not isinstance(v, int) or not 0 <= v <= 255
                                 for a, v in memory.items()):
        raise ValueError('invalid bounded memory')
    mem = dict(memory); r = list(regs); r[0] = 0
    pc = 0x8a56; trace = []; writes = []; calls = []
    native_layout = code[0x8b10-g.START:0x8b14-g.START] == bytes.fromhex('637f8500')
    native_ops = dict(zip(
        (0x8b10,0x8b52,0x8b56,0x8b5a,0x8b5e,0x8b60,0x8b62,0x8b66,0x8b6a,
         0x8b14,0x8b16,0x8b1a,0x8b1e,0x8b22,0x8b24,0x8b26,0x8b28,0x8b2a,
         0x8b2c,0x8b2e,0x8b30,0x8b32,0x8b36,0x8b3a,0x8b3e,0x8b40,0x8b42,
         0x8b46,0x8b4a,0x8b4e,0x8b50),
        ((0x8b10,'637f8500'),(0x8b14,'3385b400'),(0x8b18,'03450500'),
         (0x8b1c,'3388f500'),(0x8b20,'8505'),(0x8b22,'2a97'),(0x8b24,'a302a800'),
         (0x8b28,'1377f70f'),(0x8b2c,'f9bf'),(0x8b2e,'a297'),(0x8b30,'a382e700'),
         (0x8b34,'93076042'),(0x8b38,'b387c702'),(0x8b3c,'1904'),(0x8b3e,'0a06'),
         (0x8b40,'f240'),(0x8b42,'d244'),(0x8b44,'4249'),(0x8b46,'b249'),
         (0x8b48,'8545'),(0x8b4a,'b697'),(0x8b4c,'23918700'),(0x8b50,'23920700'),
         (0x8b54,'0e96'),(0x8b56,'13064609'),(0x8b5a,'6244'),(0x8b5c,'b7070400'),
         (0x8b60,'03a30705'),(0x8b64,'03450600'),(0x8b68,'0561'),(0x8b6a,'0283'))))
    if stub is not None:
        if not isinstance(stub, dict) or set(stub) != {'target', 'return', 'writes'}:
            raise ValueError('invalid opaque stub')
        if any(type(stub[k]) is not int or not 0 <= stub[k] <= MASK for k in ('target', 'return')):
            raise ValueError('invalid opaque stub value')
        if not isinstance(stub['writes'], list) or len(stub['writes']) > 64:
            raise ValueError('invalid opaque stub writes')

    def access(addr, size, value=None):
        addresses = [(addr + i) & MASK for i in range(size)]
        if any(a not in mem for a in addresses):
            raise ValueError('unmapped memory')
        if value is None:
            return sum(mem[a] << (8*i) for i, a in enumerate(addresses))
        for i, a in enumerate(addresses): mem[a] = (value >> (8*i)) & 255
        writes.append((addr, size, value))

    for _ in range(limit):
        expected = OPS.get(pc)
        if pc == 0x8a7e:
            expected = ('630cf700', '638ca700')
        continuation = {0x8a90:'8547', 0x8a92:'630df502', 0x8ab6:'8547',
                        0x8ab8:'0546', 0x8aba:'630af500', 0x8abe:'f240',
                        0x8ac0:'6244', 0x8ac2:'d244', 0x8ac4:'4249',
                        0x8ac6:'b249', 0x8ac8:'0561', 0x8aca:'8280',
                        0x8acc:'0146', 0x8b6c:'8280',
                        0x8ace:'93076042', 0x8ad2:('b307f602', 'b387c702'), 0x8ad6:'97260020',
                        0x8ada:'9386666b', 0x8ade:'6177', 0x8ae0:'134757f5',
                        0x8ae4:'9375f40f', 0x8ae8:'9907', 0x8aea:'b697',
                        0x8aec:'2390e700', 0x8af0:'2382b700', 0x8af4:'13578400',
                        0x8af8:'ce95', 0x8afa:'a381e700', 0x8afe:'2e97',
                        0x8b00:'23813701', 0x8b04:'1377f70f', 0x8b08:'8145',
                        0x8b0a:'13950501', 0x8b0e:'4181', 0x8b10:'63618504',
                        0x8b14:'a297', 0x8b16:'a382e700', 0x8b1a:'93076042',
                        0x8b1e:'b307f602', 0x8b22:'1904', 0x8b24:'0a06',
                        0x8b26:'f240', 0x8b28:'d244', 0x8b2a:'4249', 0x8b2c:'b249',
                        0x8b2e:'8545', 0x8b30:'b697', 0x8b32:'23918700',
                        0x8b36:'23920700', 0x8b3a:'93874109', 0x8b3e:'3e96',
                        0x8b40:'6244', 0x8b42:'b7070400', 0x8b46:'03a30705',
                        0x8b4a:'03450600', 0x8b4e:'0561', 0x8b50:'0283',
                        0x8b52:'3385b400', 0x8b56:'03450500', 0x8b5a:'3388b700',
                        0x8b5e:'8505', 0x8b60:'2a97', 0x8b62:'a302a800',
                        0x8b66:'1377f70f', 0x8b6a:'45b7'}
        if expected is None: expected = continuation.get(pc)
        if expected is None: raise ValueError(f'unsupported instruction or path at {pc:#x}')
        physical_pc = pc
        if native_layout and pc in native_ops:
            physical_pc, expected = native_ops[pc]
        choices = (expected,) if isinstance(expected, str) else expected
        insn = next((bytes.fromhex(x) for x in choices
                     if code[physical_pc-g.START:physical_pc-g.START+len(bytes.fromhex(x))] == bytes.fromhex(x)), None)
        if insn is None: raise ValueError(f'unsupported instruction at {pc:#x}')
        if fetch_trace is not None:
            fetch_trace.append(physical_pc)
        trace.append((pc, tuple(r), tuple(writes)))
        if pc in (0x8a8e, 0x8ab4):
            before = tuple(r)
            target = execute_indirect(insn, r, physical_pc)
            if stub is None or calls:
                return {'pc': pc, 'target': target, 'boundary': 'opaque_call', 'registers': r, 'writes': writes, 'trace': trace, 'memory': mem, **({'calls': calls} if stub is not None else {})}
            if target != stub['target'] or stub['target'] & 1:
                raise ValueError('unknown indirect target')
            calls.append((pc, target, before))
            for item in stub['writes']:
                if (not isinstance(item, (tuple, list)) or len(item) != 3 or
                    any(type(v) is not int for v in item)):
                    raise ValueError('invalid stub write')
                addr, size, value = item
                if not 0 <= addr <= MASK or size not in (1, 2, 4) or not 0 <= value < (1 << (8*size)) or addr + size - 1 > MASK:
                    raise ValueError('invalid stub write')
                access(addr, size, value)
            r[10] = stub['return']
            pc += 2
            continue
        if pc == 0x8b50:
            return {'pc': physical_pc, 'target': execute_indirect(insn, r, physical_pc), 'boundary': 'opaque_tail', 'registers': r, 'writes': writes,
                    'trace': trace, 'memory': mem, 'calls': calls}
        if pc in (0x8aca, 0x8b6c):
            return {'pc': pc, 'registers': r, 'writes': writes, 'trace': trace, 'memory': mem, 'calls': calls,
                    'return_pc': execute_indirect(insn, r, physical_pc), 'boundary': 'opaque_return'}
        nxt = pc + (len(bytes.fromhex(continuation[pc])) if native_layout and pc in native_ops else len(insn))
        if 0x8ace <= pc <= 0x8aea: execute_pack_op(pc, insn, r, physical_pc)
        elif pc in (0x8aec, 0x8af0, 0x8afa, 0x8b00, 0x8b16, 0x8b32, 0x8b36, 0x8b62):
            execute_store(insn, r, access)
        elif pc in (0x8af4, 0x8b04, 0x8b0a, 0x8b66): execute_imm_logic_shift(insn, r)
        elif pc in (0x8af8, 0x8afe, 0x8b60): execute_c_add(insn, r)
        elif pc == 0x8b08: execute_c_li(insn, r)
        elif pc == 0x8b0e: execute_c_shift(insn, r)
        elif pc in (0x8a5a, 0x8a76, 0x8a7e, 0x8a92, 0x8a9a, 0x8aa2, 0x8aba, 0x8b10):
            target = execute_branch(insn, r, physical_pc)
            if native_layout and pc == 0x8b10:
                physical_to_logical = {p: logical for logical, (p, _) in native_ops.items()}
                if target not in physical_to_logical:
                    raise ValueError('unsupported native branch target')
                nxt = physical_to_logical[target]
            else:
                nxt = target
        elif pc == 0x8b14: execute_c_add(insn, r)
        elif pc in (0x8b1a, 0x8b1e): execute_mul_addi(insn, r)
        elif pc == 0x8b22: execute_c_addi(insn, r)
        elif pc == 0x8b24: execute_c_shift(insn, r)
        elif pc in (0x8b26,0x8b28,0x8b2a,0x8b2c,0x8b40,0x8b46,0x8b4a,0x8b56,
                    0x8a6a,0x8a86,0x8aaa,0x8a96,0x8abe,0x8ac0,0x8ac2,0x8ac4,0x8ac6):
            execute_load(insn, r, access)
        elif pc == 0x8b2e: execute_c_li(insn, r)
        elif pc == 0x8b30: execute_c_add(insn, r)
        elif pc == 0x8b3a:
            if native_layout: execute_c_add(insn, r)
            else: execute_mul_addi(insn, r)
        elif pc == 0x8b3e:
            if native_layout: execute_mul_addi(insn, r)
            else: execute_c_add(insn, r)
        elif pc == 0x8b42: execute_upper(insn, r, physical_pc)
        elif pc == 0x8b4e: execute_c_addi(insn, r)
        elif pc == 0x8b52: execute_r_add(insn, r)
        elif pc == 0x8b5a: execute_r_add(insn, r)
        elif pc == 0x8b5e: execute_c_addi(insn, r)
        elif pc == 0x8b6a:
            target = compressed_target(insn, r, physical_pc)
            if native_layout:
                physical_to_logical = {p: logical for logical, (p, _) in native_ops.items()}
                if target not in physical_to_logical and target != 0x8b0a:
                    raise ValueError('unsupported native jump target')
                nxt = physical_to_logical.get(target, target)
            else:
                nxt = target
        elif pc == 0x8a56: execute_mul_addi(insn, r)
        elif pc == 0x8a5e: execute_c_addi(insn, r)
        elif pc in (0x8a60,0x8a62,0x8a64,0x8a66,0x8a68):
            execute_store(insn, r, access)
        elif pc in (0x8a6e,0x8a70,0x8a72,0x8a74,0x8ab2):
            execute_c_mv(insn, r)
        elif pc in (0x8a7a,0x8a9e): execute_upper(insn, r, physical_pc)
        elif pc in (0x8a7c,0x8aa0): execute_c_addi(insn, r)
        elif pc in (0x8a82,0x8aa6): execute_upper(insn, r, physical_pc)
        elif pc in (0x8a8a,0x8aae): execute_mul_addi(insn, r)
        elif pc in (0x8a90, 0x8ab6, 0x8ab8, 0x8acc): execute_c_li(insn, r)
        elif pc == 0x8ac8: execute_c_addi(insn, r)
        else: raise ValueError('unsupported operation')
        pc = nxt
    raise ValueError('instruction budget exhausted')


def verify(reference, native):
    g.attr.attribute(reference, native)
    cases = 0
    for length in (0, 1, 1039):
        for lane in (0, 1):
            regs = [0]*32
            regs[1:4] = [0x12345679, 0x1020, 0x2000]
            regs[8:14] = [8, 9, 0x1234, 11, 12, length]
            mem = {a: 0 for a in range(0x1000, 0x1020)}
            mem.update({a: 0 for a in range(0x2096, 0x209c)})
            mem.update({a: 0 for a in range(0x4013c, 0x40140)})
            mem[0x2096], mem[0x2097] = ((0x34, 0x12) if lane == 0 else (0, 0))
            mem[0x209a], mem[0x209b] = 0x34, 0x12
            mem[0x4013c], mem[0x4013d], mem[0x4013e], mem[0x4013f] = 0x79, 0x56, 0x34, 0x12
            a, b = execute(reference, regs, mem), execute(native, regs, mem)
            # Encodings at 8a7e differ but reachable state and instruction PC agree.
            if a != b or a['pc'] != (0x8a8e if lane == 0 else 0x8ab4):
                raise ValueError('call boundary mismatch')
            cases += 1
    return {'passed': True, 'cases': cases, 'resident_call_executed': False,
            'hardware_validated': False, 'full_equivalence_proved': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference', required=True, type=Path)
    p.add_argument('--native', required=True, type=Path)
    args = p.parse_args()
    print(json.dumps(verify(g.attr.window(args.reference), g.attr.window(args.native)), indent=2))


if __name__ == '__main__': main()
