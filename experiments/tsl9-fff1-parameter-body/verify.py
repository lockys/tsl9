"""Read-only fixed-image and disassembly witness; never executes target code."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EVIDENCE = ROOT / 'analysis/incoming-protocol-2026-10-24/evidence.json'
IMAGE_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
EVIDENCE_HASH = '3e3cc552e1f1787ab431f97ca42c8a8f05e25008495b135fd10be51e7b99049b'
# Independently pinned semantic anchors; full callback bytes checked against evidence.
OPS = {
    0x888c:'lbu a6, 8(a1)', 0x8890:'andi a6, a6, 32',
    0x8894:'bnez a6, 0x8a52', 0x8898:'lbu a7, 0(a1)',
    0x889c:'li a6, 2', 0x889e:'beq a7, a6, 0x88a6',
    0x88a6:'lw a6, 4(a1)', 0x88b0:'lhu a6, 0(a6)',
    0x88b4:'slli a6, a6, 0x10', 0x88b6:'srli a6, a6, 0x10',
    0x88ba:'bne a6, a7, 0x88ca', 0x88c2:'lw t1, 324(a5)',
    0x88c8:'jr t1', 0x88ca:'mv a4, gp', 0x88ce:'lw a4, 36(a4)',
    0x88d0:'lhu a4, 0(a4)', 0x88d4:'bne a6, a4, 0x88a2',
    0x88d8:'lhu a4, 10(a1)', 0x88dc:'lhu a5, 42(gp)',
    0x88e0:'bne a4, a5, 0x88a2', 0x8900:'mv s3, a0',
    0x8902:'mv s4, a2', 0x8904:'mv s2, a3', 0x8906:'jal 0x81b0',
    0x8912:'sub a5, a0, a5', 0x8916:'bleu a5, a4, 0x891e',
    0x893e:'bltu a5, s2, 0x8962', 0x8962:'add a5, s4, s0',
    0x896a:'lbu a5, 0(a5)', 0x8970:'li a4, 85', 0x8986:'li a4, 127',
    0x89a4:'sb a5, 164(gp)', 0x89ae:'sb a5, 165(gp)',
    0x89c2:'sh a4, 142(gp)', 0x89e0:'li a3, 1040',
    0x89fa:'lhu a2, 138(gp)', 0x89fe:'li a4, 1039',
    0x8a12:'auipc a3, 0x20003', 0x8a16:'addi a3, a3, -58',
    0x8a1c:'sb a5, 0(a3)', 0x8a2e:'lbu a4, 165(gp)',
    0x8a32:'bne a4, a5, 0x8a4c', 0x8a36:'lhu a3, 142(gp)',
    0x8a3a:'auipc a2, 0x20003', 0x8a3e:'addi a2, a2, -98',
    0x8a42:'lbu a1, 164(gp)', 0x8a46:'mv a0, s3',
    0x8a48:'jal ra, 0x14056', 0x8a4c:'sb zero, 156(gp)',
}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def check(image, evidence, identity=True):
    def need(ok, why):
        if not ok:
            raise ValueError(why)
    need(len(image) == 76800, 'image length')
    if identity:
        need(digest(image) == IMAGE_HASH and digest(evidence) == EVIDENCE_HASH, 'input identity')
    at = lambda addr, size: image[addr - 0x8000:addr - 0x8000 + size]
    need(at(0x1ab84, 4) == bytes.fromhex('44ab0100'), 'initial pointer')
    need(at(0x1ab44, 2) == bytes.fromhex('f1ff'), 'candidate value')
    need(at(0x19dfc, 12) == bytes.fromhex('000000008c88000000000000'), 'callback table')
    f = next(x for x in json.loads(evidence)['selected_functions'] if x['start'] == 0x888c)
    need(f['end'] == 0x8a56 and len(f['operations']) == 153, 'callback extent')
    pc = 0x888c
    ops = {}
    for op in f['operations']:
        raw = bytes.fromhex(op['bytes'])
        need(op['addr'] == pc and len(raw) in (2, 4) and at(pc, len(raw)) == raw, 'instruction bytes/coverage')
        ops[pc] = op['opcode']
        pc += len(raw)
    need(pc == 0x8a56 and all(ops.get(k) == v for k, v in OPS.items()), 'semantic anchors')
    need(0x8a12 + 0x20003000 - 58 == 0x8a3a + 0x20003000 - 98 == 0x2000b9d8, 'buffer address')

def main():
    image, evidence = IMAGE.read_bytes(), EVIDENCE.read_bytes()
    check(image, evidence)
    # Mutations bypass identity so each local byte or semantic witness must reject.
    for addr in (0x1ab84, 0x1ab44, 0x19e00, 0x88a6, 0x88b0, 0x88d4,
                 0x88e0, 0x8902, 0x8906, 0x896a, 0x89e0, 0x8a1c, 0x8a32, 0x8a48):
        altered = bytearray(image)
        altered[addr - 0x8000] ^= 1
        try:
            check(altered, evidence, identity=False)
        except ValueError:
            continue
        raise AssertionError('mutation accepted at %x' % addr)
    doc = json.loads(evidence)
    f = next(x for x in doc['selected_functions'] if x['start'] == 0x888c)
    next(x for x in f['operations'] if x['addr'] == 0x88b0)['opcode'] = 'lhu a6, 2(a6)'
    try:
        check(image, json.dumps(doc).encode(), identity=False)
    except ValueError:
        pass
    else:
        raise AssertionError('semantic mutation accepted')
    altered = bytearray(image)
    altered[0] ^= 1
    try:
        check(altered, evidence)
    except ValueError:
        pass
    else:
        raise AssertionError('identity mutation accepted')
    print('PASS: fixed image, 153 instructions, 14 local byte + 1 semantic + 1 identity mutations')

if __name__ == '__main__':
    main()
