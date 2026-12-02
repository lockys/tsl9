"""Static bit-field comparison only; never executes target instructions."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_1467a.inc'
BIN_PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_PIN = '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35'
BASE = 0x8000
FIELDS = ('pc', 'raw', 'length', 'op', 'rd', 'rs1', 'rs2', 'imm', 'target')
EXPECTED = [
 (0x14682,0x00e69a63,4,'bne',None,13,14,20,0x14696),
 (0x14686,0x02d14783,4,'lbu',15,2,None,45,None),
 (0x1468a,0x02c14703,4,'lbu',14,2,None,44,None),
 (0x1468e,0x07a2,2,'c.slli',15,15,None,8,None),
 (0x14690,0x8fd9,2,'c.or',15,15,14,None,None),
 (0x14692,0x3ff7f793,4,'andi',15,15,None,1023,None),
]

def check(ok, message):
    if not ok:
        raise ValueError(message)

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def decode(data, pc):
    off = pc - BASE
    check(not (pc & 1) and off >= 0 and off + 2 <= len(data), 'instruction boundary or truncation')
    h = int.from_bytes(data[off:off + 2], 'little')
    d = dict(pc=pc, raw=h, length=2, op=None, rd=None, rs1=None, rs2=None, imm=None, target=None)
    if h & 3 != 3:
        rd, rs2 = (h >> 7) & 31, (h >> 2) & 31
        if h & 3 == 2 and h >> 13 == 0 and rd and not (h & 0x1000) and rs2:
            d.update(op='c.slli', rd=rd, rs1=rd, imm=rs2)
        elif h & 3 == 1 and h >> 13 == 4 and (h >> 10) & 7 == 3 and not (h & 0x1000) and (h >> 5) & 3 == 2:
            rd = 8 + ((h >> 7) & 7)
            d.update(op='c.or', rd=rd, rs1=rd, rs2=8 + ((h >> 2) & 7))
        else:
            raise ValueError('unsupported compressed instruction')
        return d
    check(h & 31 != 31 and off + 4 <= len(data), 'unsupported length or truncation')
    w = int.from_bytes(data[off:off + 4], 'little')
    d.update(raw=w, length=4)
    op, f, rd, r1, r2 = w & 127, (w >> 12) & 7, (w >> 7) & 31, (w >> 15) & 31, (w >> 20) & 31
    if op == 3 and f == 4:
        d.update(op='lbu', rd=rd, rs1=r1, imm=signed(w >> 20, 12))
    elif op == 0x13 and f == 7:
        d.update(op='andi', rd=rd, rs1=r1, imm=signed(w >> 20, 12))
    elif op == 0x63 and f == 1:
        imm = signed(((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1, 13)
        d.update(op='bne', rs1=r1, rs2=r2, imm=imm, target=pc + imm)
    else:
        raise ValueError('unsupported instruction')
    return d

def survey(data):
    pc = 0x14682
    instructions = []
    while pc < 0x14696:
        ins = decode(data, pc)
        instructions.append(ins)
        check(ins['op'] != 'bne' or pc == 0x14682, 'intervening branch')
        pc += ins['length']
    check(pc == 0x14696, 'join is not an instruction boundary')
    check([tuple(i[k] for k in FIELDS) for i in instructions] == EXPECTED, 'instruction or operand mismatch')
    check(instructions[0]['target'] == pc and instructions[0]['pc'] + instructions[0]['length'] == 0x14686, 'branch edges')
    return dict(branch=instructions[0], fallthrough=instructions[1:], join=pc,
        comparison={'taken': {'segment_memory_reads': [], 'segment_memory_writes': [], 'segment_register_destinations': []},
                    'fallthrough': {'segment_memory_reads': [{'pc': 0x14686, 'address': 'sp+45', 'bytes': 1, 'kind': 'unsigned'}, {'pc': 0x1468a, 'address': 'sp+44', 'bytes': 1, 'kind': 'unsigned'}],
                                    'segment_memory_writes': [], 'segment_register_destinations': [{'pc': i['pc'], 'register': i['rd']} for i in instructions[1:]]}},
        dataflow='Conditional on fallthrough and successful completion: x15 = ((zero_extend8(mem[sp+45]) << 8) | zero_extend8(mem[sp+44])) & 1023; x14 = zero_extend8(mem[sp+44]). Taken path performs none of these segment operations.',
        limitations=['No actual state, branch outcome, execution, reachability, valid memory or fault-free completion inferred.', 'The previous external slot may modify arbitrary memory; no stack contents or caller-saved register values are assumed.', 'Join is the boundary reached by sequential decoding; no intervening control transfer is supported or present in the checked segment. Effects at and after the join are excluded.'])

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main():
    before = after = None
    result = None
    error = None
    try:
        data, source = BIN.read_bytes(), SOURCE.read_bytes()
        before = (digest(data), digest(source))
        check(before == (BIN_PIN, SOURCE_PIN), 'pre-pin mismatch')
        result = survey(data)
    except (OSError, ValueError) as exc:
        error = str(exc)
    try:
        after = (digest(BIN.read_bytes()), digest(SOURCE.read_bytes()))
        check(after == (BIN_PIN, SOURCE_PIN) and after == before, 'post-pin mismatch')
    except (OSError, ValueError) as exc:
        error = str(exc)
    output = {'bounded_passed': error is None, 'passed': False, 'input_sha256_before': before, 'input_sha256_after': after}
    if error is None:
        output.update(result)
    else:
        output['error'] = error
    print(json.dumps(output, indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
