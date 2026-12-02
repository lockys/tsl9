"""Offline listing interpreter for the pinned V1.31 helper; not a CPU emulator."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MASK = 0xffffffff


def load():
    evidence = json.loads((ROOT / 'experiments/tsl9-resident-arithmetic-helper/evidence-v1.json').read_text())
    image = (ROOT / evidence['firmware']).read_bytes()
    if hashlib.sha256(image).hexdigest() != '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22':
        raise ValueError('candidate image changed')
    ops = evidence['selected_functions'][0]['operations']
    pc = 0x6df1a
    for op in ops:
        raw = bytes.fromhex(op['bytes'])
        if op['addr'] != pc or len(raw) != op['size'] or image[pc-0x40000:pc-0x40000+len(raw)] != raw:
            raise ValueError('listing bytes or boundary changed')
        pc += len(raw)
    if pc != 0x6e2ac:
        raise ValueError('helper truncated')
    table = image[0x6e95c-0x40000:0x6ea5c-0x40000]
    if table != bytes(i.bit_length() for i in range(256)):
        raise ValueError('table changed')
    return {o['addr']: o for o in ops}, table


def run(n, d, program=None):
    if not (0 <= n < 1 << 64 and 0 <= d < 1 << 64):
        raise ValueError('invalid register pair')
    ops, table = program or load()
    r = dict(a0=n & MASK, a1=n >> 32, a2=d & MASK, a3=d >> 32)
    pc = 0x6df1a
    def val(x):
        return int(x, 0) if x[0] in '-0123456789' else r.get(x, 0)
    for _ in range(150):
        ins = ops[pc]; parts = ins['opcode'].replace(',', '').split(); op = parts[0]; a = parts[1:]
        nextpc = pc + ins['size']
        if op == 'ret':
            return r['a0'], r['a1']
        if op in ('j', 'bnez', 'beqz', 'bltu', 'bleu', 'beq'):
            cond = (op == 'j' or op == 'bnez' and val(a[0]) != 0 or op == 'beqz' and val(a[0]) == 0 or
                    op == 'bltu' and val(a[0]) < val(a[1]) or op == 'bleu' and val(a[0]) <= val(a[1]) or
                    op == 'beq' and val(a[0]) == val(a[1]))
            if cond: nextpc = val(a[-1])
        else:
            if op in ('mv', 'li'): result = val(a[1])
            elif op == 'lui': result = val(a[1]) << 12
            elif op == 'auipc': result = pc + (val(a[1]) << 12)
            elif op == 'qk.c.lbu':
                address = val(a[1][2:-1])
                if not 0x6e95c <= address < 0x6ea5c: raise ValueError('table read outside range')
                result = table[address - 0x6e95c]
            else:
                x, y = val(a[1]), val(a[2])
                if op in ('add', 'addi'): result = x + y
                elif op == 'sub': result = x - y
                elif op in ('sll', 'slli'): result = x << (y & 31)
                elif op in ('srl', 'srli'): result = x >> (y & 31)
                elif op == 'or': result = x | y
                elif op == 'and': result = x & y
                elif op == 'xori': result = x ^ y
                elif op == 'sltu': result = int(x < y)
                elif op == 'mul': result = x * y
                elif op == 'divu': result = x // y if y else MASK
                elif op == 'remu': result = x % y if y else x
                else: raise ValueError('unknown instruction: ' + op)
            r[a[0]] = result & MASK
        pc = nextpc
    raise ValueError('helper did not return')
