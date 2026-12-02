"""Static bounded bit decoding and candidate identity checks; never executes C."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CANDIDATE = HERE / 'candidate.c'
INPUTS = (BIN, CANDIDATE)
BASE, START, END = 0x8000, 0x140ba, 0x140d0
PIN = bytes.fromhex('9787ff1f 9387a76d 9786ff1f 83d6466d 3e87 6380d40e')
BIN_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
C_HASH = '3a373b7b23de3afe0ab3949a3b56bf74e2199718074dc870bbce05c3b9be9604'
EXPECTED = [(0x140ba, 'auipc', 15, 0x1fff8000), (0x140be, 'addi', 15, 15, 0x6da),
            (0x140c2, 'auipc', 13, 0x1fff8000), (0x140c6, 'lhu', 13, 13, 0x6d4),
            (0x140ca, 'c.mv', 14, 15), (0x140cc, 'beq', 9, 13, 0x141ac)]

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def decode(raw):
    require(len(raw) == END - START, 'window length')
    out = []
    for off, size in ((0, 4), (4, 4), (8, 4), (12, 4), (16, 2), (18, 4)):
        pc = START + off
        w = int.from_bytes(raw[off:off + size], 'little')
        if size == 2:
            require((w & 0xf003) == 0x8002 and (w >> 7) & 31 and (w >> 2) & 31, 'unsupported compressed instruction')
            out.append((pc, 'c.mv', (w >> 7) & 31, (w >> 2) & 31))
        elif w & 127 == 0x17:
            out.append((pc, 'auipc', (w >> 7) & 31, w & 0xfffff000))
        elif w & 127 in (0x13, 0x03):
            op = w & 127
            require((w >> 12) & 7 == (0 if op == 0x13 else 5), 'unsupported I instruction')
            out.append((pc, 'addi' if op == 0x13 else 'lhu', (w >> 7) & 31,
                        (w >> 15) & 31, signed(w >> 20, 12)))
        elif w & 127 == 0x63:
            require((w >> 12) & 7 == 0, 'unsupported branch')
            imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
            out.append((pc, 'beq', (w >> 15) & 31, (w >> 20) & 31, pc + signed(imm, 13)))
        else:
            raise ValueError('unsupported opcode')
    return out

def addresses(decoded):
    return ((decoded[0][0] + decoded[0][3] + decoded[1][4]) & 0xffffffff,
            (decoded[2][0] + decoded[2][3] + decoded[3][4]) & 0xffffffff)

def candidate_guard(data):
    require(b'\\' not in data and b'??' not in data and b'\r' not in data, 'translation hazard')
    require(sha(data) == C_HASH, 'candidate exact structure/content')

def negatives(raw, candidate):
    for bit in range(len(raw) * 8):
        m = bytearray(raw)
        m[bit // 8] ^= 1 << (bit % 8)
        try:
            actual = decode(m)
        except ValueError:
            continue
        require(actual != EXPECTED, 'decoder negative accepted')
    edits = [(b's1 == ram_2000c796', b's1 != ram_2000c796'),
             (b'0x141acu', b'0x140d0u'), (b'0x2000c794u', b'0x2000c796u'),
             (b'uint16_t ram_2000c796', b'uint32_t ram_2000c796'),
             (b'/* Partial', b'// \\\n/* Partial')]
    for old, new in edits:
        require(old in candidate, 'candidate mutation missing')
        try:
            candidate_guard(candidate.replace(old, new, 1))
        except ValueError:
            continue
        raise ValueError('candidate negative accepted')
    return len(raw) * 8, len(edits)

def snapshot():
    hashes, errors = {}, {}
    for path in INPUTS:
        name = str(path.relative_to(ROOT))
        try:
            hashes[name] = sha(path.read_bytes())
        except OSError as exc:
            hashes[name] = None
            errors[name] = str(exc)
    return hashes, errors

def main():
    before, pre_errors = snapshot()
    error, counts, decoded = None, None, None
    try:
        require(not pre_errors, 'pre-snapshot read failure')
        image = BIN.read_bytes()
        require(len(image) == 76800 and sha(image) == BIN_HASH, 'BIN identity')
        raw = image[START - BASE:END - BASE]
        require(raw == PIN, 'window identity')
        decoded = decode(raw)
        require(decoded == EXPECTED, 'decoded fields')
        require(addresses(decoded) == (0x2000c794, 0x2000c796), 'address derivation')
        candidate = CANDIDATE.read_bytes()
        candidate_guard(candidate)
        counts = negatives(raw, candidate)
    except Exception as exc:
        error = str(exc) or type(exc).__name__
    finally:
        after, post_errors = snapshot()
    if post_errors:
        error = (error + '; ' if error else '') + 'post-snapshot read failure'
    if before != after:
        error = (error + '; ' if error else '') + 'snapshot changed during check'
    report = {'local_checks': error is None, 'passed': False, 'reason': 'static candidate only',
              'snapshot_pre': before, 'snapshot_post': after, 'snapshot_errors_pre': pre_errors,
              'snapshot_errors_post': post_errors, 'error': error, 'decoded': decoded,
              'addresses': addresses(decoded) if decoded == EXPECTED else None, 'negatives': counts}
    print(json.dumps(report, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
