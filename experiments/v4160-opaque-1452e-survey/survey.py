from pathlib import Path
import hashlib, json, sys

root = Path(__file__).resolve().parents[2]
path = root / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
sha = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
expected = bytes.fromhex('26858145eff04fe70145efe08fd9b1be26858d45eff04fe60945c5bf8d452685eff08fe5')

def need(condition, message):
    if not condition:
        raise ValueError(message)

def jal(pc, raw):
    w = int.from_bytes(raw, 'little')
    need((w & 127, (w >> 7) & 31) == (0x6f, 1), 'not JAL ra')
    imm = ((w >> 31 & 1) << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
    return (pc + imm - (1 << 21 if imm & (1 << 20) else 0)) & 0xffffffff

def cj(pc, raw):
    h = int.from_bytes(raw, 'little')
    need((h & 3, h >> 13) == (1, 5), 'not C.J')
    imm = ((h >> 12 & 1) << 11) | ((h >> 11 & 1) << 4) | ((h >> 9 & 3) << 8) | ((h >> 8 & 1) << 10) | ((h >> 7 & 1) << 6) | ((h >> 6 & 1) << 7) | ((h >> 3 & 7) << 1) | ((h >> 2 & 1) << 5)
    return pc + imm - (4096 if imm & 2048 else 0)

before = path.read_bytes()
need(len(before) == 76800 and hashlib.sha256(before).hexdigest() == sha, 'full BIN identity')
b = before[0x1452e-0x8000:0x14552-0x8000]
need(b == expected, 'survey bytes')
def at(pc, size): return b[pc-0x1452e:pc-0x1452e+size]
calls = {pc: jal(pc, at(pc, 4)) for pc in (0x14532, 0x14538, 0x14542, 0x1454e)}
jumps = {pc: cj(pc, at(pc, 2)) for pc in (0x1453c, 0x14548)}
need(calls == {0x14532:0x13ba6, 0x14538:0x12ad0, 0x14542:0x13ba6, 0x1454e:0x13ba6}, 'call targets')
need(jumps == {0x1453c:0x14098, 0x14548:0x14538}, 'jump targets')
need(path.read_bytes() == before, 'BIN changed during survey')
print(json.dumps({'passed':False, 'bounded_survey_checks_passed':True, 'bin_sha256':sha, 'range':'0x1452e..0x14552 exclusive', 'bytes':b.hex(), 'calls':{hex(k):hex(v) for k,v in calls.items()}, 'jumps':{hex(k):hex(v) for k,v in jumps.items()}, 'firmware_executed':False, 'isa_simulated':False, 'complete_cfg_proved':False, 'target_differential_tested':False}))
sys.exit(1)
