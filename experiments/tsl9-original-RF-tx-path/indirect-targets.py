#!/usr/bin/env python3
"""Bounded APP indirect-transfer inventory; no CFG or runtime target claims."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def indirect(raw):
    """Return (kind, source register, immediate), or None for non-JALR.

    Recognize real encodings, not disassembler labels. Reserved compressed
    encodings (including EBREAK) are not C.JR/C.JALR.
    """
    w = int.from_bytes(raw, 'little')
    if len(raw) == 4 and w & 0x707f == 0x67:
        rd, rs = (w >> 7) & 31, (w >> 15) & 31
        imm = (w >> 20) - (4096 if w & 0x80000000 else 0)
        return ('return' if rd == 0 and rs == 1 and imm == 0 else
                'call' if rd == 1 else 'jump', rs, imm)
    if len(raw) == 2 and w & 0xf07f in (0x8002, 0x9002):
        rs = (w >> 7) & 31
        if rs:
            call = bool(w & 0x1000)
            return ('call' if call else 'return' if rs == 1 else 'jump', rs, 0)
    return None


# Exact PCs and source-defining instructions; values are memory locations, not targets.
SITES = {
    0x175ae: (0x175a2, '0x40000 + 76 = 0x4004c'),
    0x175b6: (0x175b0, '0x40000 + 512 = 0x40200'),
    0x175c8: (0x175b8, '0x40000 + 88 = 0x40058'),
    0x175d6: (0x175ca, '0x40000 + 80 = 0x40050'),
    0x17490: (0x1748e, '0x40000 + 108 = 0x4006c'),
    0x17496: (0x17494, '0x40000 + 104 = 0x40068'),
    0x174b4: (0x174b0, '0x40000 + 464 = 0x401d0'),
    0x174d2: (0x174b6, '0x40000 + 460 = 0x401cc'),
    0x17406: (0x173f2, '0x40000 + 92 = 0x4005c'),
    0x17438: (0x17420, '0x2000c7a0 + 4 = 0x2000c7a4 (RAM)'),
    0x17474: (0x17464, '0x40000 + 88 = 0x40058'),
}


def inventory(references):
    result = []
    for f in references:
        ops = {o['addr']: o for o in f['operations']}
        for pc, o in ops.items():
            decoded = indirect(bytes.fromhex(o['bytes']))
            if not decoded:
                continue
            kind, reg, imm = decoded
            row = dict(pc=pc, instruction=o['opcode'], kind=kind, register=reg,
                       immediate=imm, continuation=pc + o['size'] if kind == 'call' else None)
            if kind != 'return':
                if pc not in SITES:
                    raise ValueError('unaccounted indirect transfer: %#x' % pc)
                load, source = SITES[pc]
                if load not in ops:
                    raise ValueError('source load outside function')
                row.update(load_pc=load, load_instruction=ops[load]['opcode'], source=source)
            result.append(row)
    if {r['pc'] for r in result if r['kind'] != 'return'} != set(SITES):
        raise ValueError('missing expected transfer')
    return result


if __name__ == '__main__':
    e = json.loads((HERE / 'evidence-v1.json').read_text(encoding='utf-8'))
    print(json.dumps(inventory(e['APP']['references']), indent=2))
