"""Offline static checks only; no target, ISA, or C execution."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SRC = ROOT / 'src/native/receive/ota_more_140a6.inc'
CANDIDATE = HERE / 'candidate.c'
START, END, BASE = 0x140a6, 0x140ba, 0x8000
PIN = bytes.fromhex('93 07 80 0a 63 8c f5 06 63 e7 b7 02 93 07 70 05 e3 8c f5 fc')
BIN_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
C_HASH = '329fe357440b66cb4413e9aa0a8547e71add0f23bdd8e086e16520b12f808c40'
EXPECTED = [(0x140a6, 'addi', 15, 0, 168),
            (0x140aa, 'branch', 0, 11, 15, 0x14122),
            (0x140ae, 'branch', 6, 15, 11, 0x140dc),
            (0x140b2, 'addi', 15, 0, 87),
            (0x140b6, 'branch', 0, 11, 15, 0x1408e)]

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def signed(n, width):
    return n - (1 << width) if n & (1 << (width - 1)) else n

def decode_branch(pc, w):
    require(w & 127 == 0x63, 'not branch')
    imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
    return (pc, 'branch', (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31, pc + signed(imm, 13))

def decode(raw):
    require(len(raw) == 20, 'window length')
    result = []
    for off in range(0, len(raw), 4):
        pc = START + off
        w = int.from_bytes(raw[off:off+4], 'little')
        op = w & 127
        if op == 0x13:
            require((w >> 12) & 7 == 0, 'not addi')
            result.append((pc, 'addi', (w >> 7) & 31, (w >> 15) & 31, signed(w >> 20, 12)))
        elif op == 0x63:
            f = (w >> 12) & 7
            require(f in (0, 6), 'unsupported branch')
            result.append(decode_branch(pc, w))
        else:
            raise ValueError('unsupported opcode or instruction width')
    return result

def identity(raw):
    require(raw == PIN, 'window identity')

def candidate_guard(data):
    # Exact byte whitelist plus explicit translation-phase-1/2 hazards. No
    # comment stripping or regex parsing before line-splice processing.
    require(b'\\' not in data and b'??' not in data and b'\r' not in data, 'phase 1/2 hazard')
    require(sha(data) == C_HASH, 'candidate structure/content')

def negatives(raw, c):
    identity_count = decoder_count = 0
    for bit in range(len(raw) * 8):
        m = bytearray(raw); m[bit // 8] ^= 1 << (bit % 8)
        try:
            identity(bytes(m))
        except ValueError:
            identity_count += 1
        else:
            raise ValueError('identity negative accepted')
        try:
            changed = decode(bytes(m))
        except ValueError:
            decoder_count += 1
        else:
            require(changed != EXPECTED, 'decoder negative accepted')
            decoder_count += 1
    edits = [(b'a1 == 0xa8u', b'a1 != 0xa8u'),
             (b'EDGE_140DC', b'EDGE_140BA'),
             (b'if (a1 > 0xa8u)', b'if (a1 < 0xa8u)'),
             (b'/* Partial', b'// \\\n/* Partial'),
             (b'/* Partial', b'??/\n/* Partial')]
    for old, new in edits:
        require(old in c and old != new, 'mutation did not change candidate')
        try:
            candidate_guard(c.replace(old, new, 1))
        except ValueError:
            continue
        raise ValueError('candidate negative accepted')
    return identity_count, decoder_count, len(edits)

def snapshot():
    hashes, errors = {}, {}
    for p in (BIN, SRC, CANDIDATE):
        name = str(p.relative_to(ROOT))
        try:
            hashes[name] = sha(p.read_bytes())
        except OSError as exc:
            hashes[name] = None
            errors[name] = str(exc)
    return hashes, errors

def main():
    before, pre_errors = snapshot()
    after, post_errors = {}, {}
    error = None
    counts = None
    try:
        require(not pre_errors, 'pre-snapshot read failure')
        require(before[str(BIN.relative_to(ROOT))] == BIN_HASH, 'BIN hash')
        image = BIN.read_bytes()
        entry = image[0x14070-BASE:0x14074-BASE]
        require(entry == bytes.fromhex('63 eb b7 02'), 'entry branch identity')
        require(decode_branch(0x14070, int.from_bytes(entry, 'little')) ==
                (0x14070, 'branch', 6, 15, 11, 0x140a6), 'entry branch fields')
        raw = image[START-BASE:END-BASE]
        identity(raw)
        require(decode(raw) == EXPECTED, 'decoded fields')
        c = CANDIDATE.read_bytes()
        candidate_guard(c)
        counts = negatives(raw, c)
    except Exception as exc:
        error = str(exc) or type(exc).__name__
    finally:
        after, post_errors = snapshot()
    if post_errors:
        error = (error + '; ' if error else '') + 'post-snapshot read failure'
    if before != after:
        error = (error + '; ' if error else '') + 'snapshot changed during check'
    report = {'local_checks': error is None, 'snapshot_pre': before, 'snapshot_post': after,
              'snapshot_errors_pre': pre_errors, 'snapshot_errors_post': post_errors,
              'passed': False, 'reason': 'partial static evidence only'}
    if error is not None:
        report['error'] = error
    else:
        report['decoded'] = EXPECTED
        report['negatives'] = {'identity_bits': counts[0], 'decoder_bits': counts[1], 'candidate_mutations': counts[2]}
    print(json.dumps(report, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
