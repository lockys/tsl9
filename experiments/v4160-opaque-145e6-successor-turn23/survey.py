"""Bounded static bit decode; no execution of target instructions."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_145e6.inc'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_PIN = '73b633043299fc857568eb17e770fdf022a59de11214ea6c70aee7699cc9f0fd'
START, BASE = 0x145e6, 0x8000
WINDOW = bytes.fromhex('2257925685679385f7ff13d6a6019376f7039a06d18eed8e139606018646b70701f0fd17fd8e93578700ed8fd18ec20713974600c1831396c7011183518f9183501099450545bac02302f104ef307fc7')

class Unsupported(ValueError):
    pass

def sign(x, bits):
    return x - (1 << bits) if x & (1 << (bits-1)) else x

def decode(data, pc, base=BASE):
    off = pc-base
    if pc & 1 or off < 0 or off+2 > len(data):
        raise Unsupported('unaligned or truncated halfword')
    h = int.from_bytes(data[off:off+2], 'little')
    r = {'pc': pc, 'size': 2, 'raw': h}
    q, f = h & 3, h >> 13
    if q != 3:
        rd, rs2 = (h >> 7) & 31, (h >> 2) & 31
        imm = sign(((h >> 12) & 1)*32 + ((h >> 2) & 31), 6)
        if q == 2 and f == 2 and rd:
            r.update(op='lw', rd=rd, rs1=2, imm=(((h >> 12)&1)<<5)|(((h>>4)&7)<<2)|(((h>>2)&3)<<6))
        elif q == 2 and f == 6:
            r.update(op='sw', rs1=2, rs2=rs2, imm=(((h>>9)&15)<<2)|(((h>>7)&3)<<6))
        elif q == 2 and f == 0 and rd and not (h & 0x1000):
            r.update(op='slli', rd=rd, rs1=rd, imm=(h>>2)&31)
        elif q == 1 and f in (0, 2) and rd:
            r.update(op='addi', rd=rd, rs1=rd if f == 0 else 0, imm=imm)
        elif q == 1 and f == 3 and rd not in (0, 2) and imm:
            r.update(op='lui', rd=rd, imm=imm << 12)
        elif q == 1 and f == 4:
            sub = (h >> 10) & 3
            a = 8 + ((h >> 7)&7)
            if sub == 0 and not h & 0x1000:
                r.update(op='srli', rd=a, rs1=a, imm=(h>>2)&31)
            elif sub == 3 and not h & 0x1000 and ((h>>5)&3) in (2, 3):
                r.update(op=('or' if ((h>>5)&3)==2 else 'and'), rd=a, rs1=a, rs2=8+((h>>2)&7))
            else:
                raise Unsupported('compressed arithmetic')
        elif q == 0 and f == 0:
            n = (((h>>7)&15)<<6)|(((h>>11)&3)<<4)|(((h>>5)&1)<<3)|(((h>>6)&1)<<2)
            if not n:
                raise Unsupported('reserved addi4spn')
            r.update(op='addi', rd=8+((h>>2)&7), rs1=2, imm=n)
        else:
            raise Unsupported('compressed opcode')
    else:
        if h & 0x1f == 0x1f or off+4 > len(data):
            raise Unsupported('long or truncated instruction')
        w = int.from_bytes(data[off:off+4], 'little')
        r.update(size=4, raw=w)
        op, rd, f3, rs1, rs2 = w&127, (w>>7)&31, (w>>12)&7, (w>>15)&31, (w>>20)&31
        if op == 0x13 and f3 in (0, 7):
            r.update(op={0:'addi', 7:'andi'}[f3], rd=rd, rs1=rs1, imm=sign(w>>20, 12))
        elif op == 0x13 and f3 in (1, 5) and w>>25 == 0:
            r.update(op={1:'slli',5:'srli'}[f3], rd=rd, rs1=rs1, imm=rs2)
        elif op == 0x37:
            r.update(op='lui', rd=rd, imm=sign(w & 0xfffff000, 32))
        elif op == 0x23 and f3 in (0, 2):
            r.update(op={0:'sb',2:'sw'}[f3], rs1=rs1, rs2=rs2, imm=sign(((w>>25)<<5)|((w>>7)&31),12))
        elif op == 0x6f:
            n = ((w>>31)<<20)|(((w>>12)&255)<<12)|(((w>>20)&1)<<11)|(((w>>21)&1023)<<1)
            n = sign(n,21)
            r.update(op='jal', rd=rd, imm=n, target=pc+n, control=True)
        elif op == 0x63 and f3 in (0,1,4,5,6,7):
            n=((w>>31)<<12)|(((w>>7)&1)<<11)|(((w>>25)&63)<<5)|(((w>>8)&15)<<1)
            n=sign(n,13)
            r.update(op={0:'beq',1:'bne',4:'blt',5:'bge',6:'bltu',7:'bgeu'}[f3],rs1=rs1,rs2=rs2,imm=n,target=pc+n,control=True)
        elif op == 0x67 and f3 == 0:
            r.update(op='jalr',rd=rd,rs1=rs1,imm=sign(w>>20,12),control=True)
        else:
            raise Unsupported('standard opcode')
    return r

def walk(data, pc=START, base=BASE, limit=128):
    out=[]
    for _ in range(limit):
        try:
            inst=decode(data, pc, base)
        except Unsupported as e:
            return out, 'unsupported: '+str(e)
        out.append(inst)
        if inst.get('control'):
            return out, 'control transfer'
        pc += inst['size']
    return out, 'unsupported: instruction limit'

def check(ok, text):
    if not ok:
        raise ValueError(text)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def main():
    before=digest(BIN.read_bytes())
    check(before == PIN, 'BIN pin')
    data=BIN.read_bytes()
    check(data[START-BASE:START-BASE+len(WINDOW)] == WINDOW, 'window pin')
    inst, stop=walk(data)
    check(stop == 'control transfer' and sum(i['size'] for i in inst)==len(WINDOW), 'boundary')
    check(inst[-1] == {'pc':0x14632,'size':4,'raw':0xc77f30ef,'op':'jal','rd':1,'imm':-50058,'target':0x82a8,'control':True}, 'call fields')
    expected = [
        ('lw',14,2,None,40),('lw',13,2,None,36),('lui',15,None,None,4096),
        ('addi',11,15,None,-1),('srli',12,13,None,26),('andi',13,14,None,63),
        ('slli',13,13,None,6),('or',13,13,12,None),('and',13,13,11,None),
        ('slli',12,13,None,16),('lw',13,2,None,64),('lui',15,None,None,-268369920),
        ('addi',15,15,None,-1),('and',13,13,15,None),('srli',15,14,None,8),
        ('and',15,15,11,None),('or',13,13,12,None),('slli',15,15,None,16),
        ('slli',14,13,None,4),('srli',15,15,None,16),('slli',12,15,None,28),
        ('srli',14,14,None,4),('or',14,14,12,None),('srli',15,15,None,4),
        ('addi',12,2,None,36),('addi',11,0,None,6),('addi',10,0,None,1),
        ('sw',None,2,14,64),('sb',None,2,15,68),('jal',1,None,None,-50058)]
    fields=lambda seq: [(i['op'],i.get('rd'),i.get('rs1'),i.get('rs2'),i.get('imm')) for i in seq]
    check(fields(inst)==expected, 'exact fields')
    def pinned(b):
        return b[START-BASE:START-BASE+len(WINDOW)] == WINDOW
    for n in range(len(WINDOW)):
        changed=bytearray(data); changed[START-BASE+n] ^= 1
        check(not pinned(changed), 'mutation guard')
    # Real field mutations must change the parsed operand/opcode or stop unsupported.
    for pos, mask in [(0,4),(1,0x80),(6,0x80),(8,0x10),(len(WINDOW)-1,0x10)]:
        changed=bytearray(data); changed[START-BASE+pos] ^= mask
        altered, reason=walk(changed)
        check(altered != inst or reason != stop, 'field mutation')
    check(walk(b'\x00',0,0)[1].startswith('unsupported'), 'short')
    check(walk(b'\x00\x00',0,0)[1].startswith('unsupported'), 'reserved')
    check(walk(b'\x13\x00',0,0)[1].startswith('unsupported'), 'truncated standard')
    check(walk(b'\x01\x00',-2,0)[1].startswith('unsupported'), 'negative offset')
    check(walk(b'\x01\x00',1,0)[1].startswith('unsupported'), 'odd pc')
    branch, why = walk(bytes.fromhex('6304b500'),0x100,0x100)
    check(why == 'control transfer' and branch[0]['op']=='beq' and branch[0]['rs1']==10 and branch[0]['rs2']==11 and branch[0]['target']==0x108, 'branch fields')
    ret, why = walk(bytes.fromhex('67800000'),0,0)
    check(why == 'control transfer' and ret[0]['op']=='jalr' and ret[0]['rs1']==1 and ret[0]['rd']==0, 'return stop')
    source=digest(SOURCE.read_bytes()) if SOURCE.exists() else None
    after=digest(BIN.read_bytes())
    check(after == before, 'BIN changed')
    print(json.dumps({'bounded_passed':True,'passed':False,'sha256_before':before,'sha256_after':after,'source_sha256':source,'source_pin_matches':source==SOURCE_PIN,'stop':stop,'instructions':inst},indent=2))
    return 1

if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as e:
        print(json.dumps({'bounded_passed':False,'passed':False,'error':str(e)}))
        raise SystemExit(1)
