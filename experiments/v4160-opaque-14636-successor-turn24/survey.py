"""Bounded, static RV32 bit decoding; never executes target instructions."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_14636.inc'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_PIN = 'a2409d505e920de9ebd7606e9f2461e27039f0f8720aaf40c7587d6c151d0d7e'
BASE, START = 0x8000, 0x14636
WINDOW = bytes.fromhex('8347a102034791025010a207d98f231ff1028347c1020347b1029d45a207d98f0545231ef102ef30dfc4')

class Unsupported(ValueError):
    pass

def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def decode(data, pc, base=BASE):
    off = pc - base
    if pc & 1 or off < 0 or off + 2 > len(data):
        raise Unsupported('unaligned or truncated halfword')
    h = int.from_bytes(data[off:off+2], 'little')
    r = dict(pc=pc, raw=h, length=2, type=None, rd=None, rs1=None, rs2=None, imm=None)
    q, f = h & 3, h >> 13
    if q != 3:
        rd, rs2 = (h >> 7) & 31, (h >> 2) & 31
        if q == 0 and f == 0:
            imm = (((h >> 7) & 15) << 6) | (((h >> 11) & 3) << 4) | (((h >> 5) & 1) << 3) | (((h >> 6) & 1) << 2)
            if not imm:
                raise Unsupported('reserved addi4spn')
            r.update(type='addi', rd=8 + ((h >> 2) & 7), rs1=2, imm=imm)
        elif q == 2 and f == 0 and rd and not h & 0x1000:
            r.update(type='slli', rd=rd, rs1=rd, imm=rs2)
        elif q == 1 and f == 2 and rd:
            r.update(type='addi', rd=rd, rs1=0, imm=signed(((h >> 12) & 1) * 32 + rs2, 6))
        elif q == 1 and f == 4 and ((h >> 10) & 3) == 3 and not h & 0x1000 and ((h >> 5) & 3) == 2:
            a = 8 + ((h >> 7) & 7)
            r.update(type='or', rd=a, rs1=a, rs2=8 + ((h >> 2) & 7))
        else:
            raise Unsupported('compressed opcode')
    else:
        if h & 31 == 31 or off + 4 > len(data):
            raise Unsupported('long or truncated instruction')
        w = int.from_bytes(data[off:off+4], 'little')
        r.update(raw=w, length=4)
        op, rd, f3, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
        if op == 3 and f3 == 4:
            r.update(type='lbu', rd=rd, rs1=rs1, imm=signed(w >> 20, 12))
        elif op == 0x23 and f3 == 1:
            r.update(type='sh', rs1=rs1, rs2=rs2, imm=signed(((w >> 25) << 5) | ((w >> 7) & 31), 12))
        elif op == 0x6f:
            n = signed(((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1), 21)
            r.update(type='jal', rd=rd, imm=n, target=pc+n, control=True)
        else:
            raise Unsupported('standard opcode')
    return r

def walk(data, pc=START, base=BASE, limit=64):
    out = []
    for _ in range(limit):
        try:
            i = decode(data, pc, base)
        except Unsupported as e:
            return out, 'unsupported: ' + str(e)
        out.append(i)
        if i.get('control'):
            return out, 'control transfer'
        pc += i['length']
    return out, 'unsupported: instruction limit'

def check(condition, message):
    if not condition:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

# Independent exact instruction ledger, including physical encoding and unused fields.
EXPECTED = [
 (0x14636,0x02a14783,4,'lbu',15,2,None,42),
 (0x1463a,0x02914703,4,'lbu',14,2,None,41),
 (0x1463e,0x1050,2,'addi',12,2,None,36),
 (0x14640,0x07a2,2,'slli',15,15,None,8),
 (0x14642,0x8fd9,2,'or',15,15,14,None),
 (0x14644,0x02f11f23,4,'sh',None,2,15,62),
 (0x14648,0x02c14783,4,'lbu',15,2,None,44),
 (0x1464c,0x02b14703,4,'lbu',14,2,None,43),
 (0x14650,0x459d,2,'addi',11,0,None,7),
 (0x14652,0x07a2,2,'slli',15,15,None,8),
 (0x14654,0x8fd9,2,'or',15,15,14,None),
 (0x14656,0x4505,2,'addi',10,0,None,1),
 (0x14658,0x02f11e23,4,'sh',None,2,15,60),
 (0x1465c,0xc4df30ef,4,'jal',1,None,None,-50100),
]
FIELDS = ('pc','raw','length','type','rd','rs1','rs2','imm')

def validate_window(data):
    off = START - BASE
    check(data[off:off+len(WINDOW)] == WINDOW, 'window pin')

def snapshot(path):
    try:
        return digest(path.read_bytes())
    except FileNotFoundError:
        return None

def main():
    before = source_before = None
    bin_recorded = source_recorded = False
    error = None
    result = None
    try:
        try:
            before = snapshot(BIN)
            bin_recorded = True
        finally:
            source_before = snapshot(SOURCE)
            source_recorded = True
        check(before == PIN, 'BIN pre-pin')
        data = BIN.read_bytes()
        check(digest(data) == PIN, 'BIN snapshot pin')
        result = survey(data)
    except OSError:
        error = 'input error'
    except ValueError as e:
        error = str(e)
    finally:
        post_error = False
        try:
            after = snapshot(BIN)
        except OSError:
            post_error = True
        try:
            source_after = snapshot(SOURCE)
        except OSError:
            post_error = True
        if post_error:
            error = 'posthash input error'
        elif bin_recorded and after != before:
            error = 'BIN posthash mismatch'
        elif source_recorded and source_after != source_before:
            error = 'source posthash mismatch'
    if error is not None:
        print(json.dumps(dict(bounded_passed=False, passed=False, error=error)))
    else:
        print(json.dumps(dict(bounded_passed=True, passed=False, sha256_before=before, sha256_after=after,
                              source_sha256=source_before, source_sha256_after=source_after,
                              source_pin_matches=source_before == SOURCE_PIN, **result), indent=2))
    return 1

def survey(data):
    off = START - BASE
    validate_window(data)
    ins, stop = walk(data)
    check(stop == 'control transfer' and [tuple(i[k] for k in FIELDS) for i in ins] == EXPECTED, 'instruction ledger or boundary')
    check(ins[-1].get('target') == 0x82a8 and sum(i['length'] for i in ins) == len(WINDOW), 'call target')
    for pos in range(len(WINDOW)):
        for bit in range(8):
            b = bytearray(data); b[off+pos] ^= 1 << bit
            try:
                validate_window(b)
            except ValueError as e:
                check(str(e) == 'window pin', 'mutation rejection error')
            else:
                raise ValueError('mutation accepted')
    # Each mutation changes a specific decoded field or is rejected, not merely the raw bits.
    for pos, mask, field in [(0, 4, 'type'), (0, 0x80, 'rd'), (1, 0x80, 'rs1'), (2, 0x10, 'imm'), (len(WINDOW)-1, 0x10, 'imm')]:
        b = bytearray(data); b[off+pos] ^= mask
        try:
            changed = decode(b, ins[-1]['pc'] if pos == len(WINDOW)-1 else START)
            original = ins[-1] if pos == len(WINDOW)-1 else ins[0]
            check(changed[field] != original[field], 'field mutation: '+field)
        except Unsupported:
            pass
    for b, pc in [(b'',0), (b'\x00',0), (b'\x00\x00',0), (b'\x83\x47',0), (b'\x1f\x00\x00\x00',0), (b'\x01\x00',1), (b'\x01\x00',-2)]:
        check(walk(b,pc,0)[1].startswith('unsupported'), 'boundary rejection')
    check(walk(WINDOW, START, START, limit=1)[1] == 'unsupported: instruction limit', 'limit')
    for length in range(len(WINDOW)):
        check(walk(WINDOW[:length], START, START)[1].startswith('unsupported'), 'truncation')
    changed = bytearray(WINDOW); changed[0x14644 - START + 2] ^= 0x10
    check(decode(changed, 0x14644, START)['rs2'] != 15, 'rs2 mutation')
    return dict(stop=stop, instructions=ins)

if __name__ == '__main__':
    raise SystemExit(main())
