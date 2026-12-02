"""Offline bit-field checks only. No firmware or candidate execution."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SRC = ROOT / 'src/native/receive/ota_entry_14056.inc'
BASE = 0x8000
START, END = 0x14056, 0x14098  # half open
REFERENCE = bytes.fromhex('31 71 22 dd 26 db 4a d9 06 df 4e d7 93 07 50 05 aa 84 32 84 36 89 63 81 f5 02 63 eb b7 02 93 07 50 04 63 8b f5 00 63 ef f5 02 93 87 e5 fa 93 f7 f7 0f 05 47 63 68 f7 02 ca 86 22 86 26 85 ef 50 7f bb')
BIN_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
C_HASH = '38aaa8f0eccb5463565fe48b122b822452b4eedb8244316bd1799b924e121923'
SRC_HASH = '33be2af04d9e54520c8b748c9a5d3efe66b1948fb7c3aa5483a933c605348e10'

def digest(b):
    return hashlib.sha256(b).hexdigest()

def require(ok, what):
    if not ok:
        raise ValueError(what)

def signed(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v

def require_identity(raw):
    require(raw == REFERENCE, 'entry bytes differ')

def decode(raw):
    out = []
    pos = 0
    while pos < len(raw):
        pc = START + pos
        require(pos + 2 <= len(raw), 'truncated instruction')
        h = int.from_bytes(raw[pos:pos+2], 'little')
        size = 4 if h & 3 == 3 else 2
        require(pos + size <= len(raw), 'truncated instruction')
        w = int.from_bytes(raw[pos:pos+size], 'little')
        if size == 4 and w & 0x7f == 0x63:
            imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
            out.append((pc, 'branch', (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31, pc + signed(imm, 13)))
        elif size == 4 and w & 0x7f == 0x6f:
            imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
            out.append((pc, 'jal', (w >> 7) & 31, pc + signed(imm, 21)))
        pos += size
    return out

def check_mutations(raw, expected):
    identity_count = 0
    for i in range(len(raw) * 8):
        m = bytearray(raw); m[i // 8] ^= 1 << (i % 8)
        try:
            require_identity(bytes(m))
        except ValueError:
            identity_count += 1
            continue
        raise ValueError('identity bit mutation accepted')

    # Every encoded bit of each B/J instruction, including opcode/type bits.
    # Compare the original instruction's decoded fields at its original PC.
    decode_count = 0
    for original in expected:
        offset = original[0] - START
        for bit in range(32):
            m = bytearray(raw); m[offset + bit // 8] ^= 1 << (bit % 8)
            try:
                mutated = decode(bytes(m))
            except ValueError:
                decode_count += 1
                continue
            require(original not in mutated, 'control instruction bit mutation accepted')
            decode_count += 1
    require(identity_count == len(raw) * 8, 'identity mutation count differs')
    require(decode_count == len(expected) * 32, 'decode mutation count differs')
    return identity_count, decode_count

def candidate_ok(b):
    return digest(b) == C_HASH

def main():
    b = BIN.read_bytes()
    require(digest(b) == BIN_HASH, 'BIN identity differs')
    require(digest(SRC.read_bytes()) == SRC_HASH, 'source fragment differs')
    raw = b[START-BASE:END-BASE]
    require_identity(raw)
    got = decode(raw)
    expected = [(0x1406c,'branch',0,11,15,0x1408e),
                (0x14070,'branch',6,15,11,0x140a6),
                (0x14078,'branch',0,11,15,0x1408e),
                (0x1407c,'branch',6,11,15,0x140ba),
                (0x1408a,'branch',6,14,15,0x140ba),
                (0x14094,'jal',1,0x9c4a)]
    require(got == expected, 'decoded control fields differ')
    c = (HERE / 'candidate.c').read_bytes()
    require(candidate_ok(c), 'candidate structure/content differs')
    # Synthetic in-memory negative controls; no file or real BIN is mutated.
    identity_count, decode_count = check_mutations(raw, expected)
    require(not candidate_ok(c.replace(b'else if', b'if', 1)), 'structural mutation accepted')
    print(json.dumps({'local_checks': True, 'decoded_edges': got,
                      'negative_controls': {'identity_bit_mutations': identity_count,
                                            'control_instruction_bit_mutations_decoded': decode_count,
                                            'candidate_structure_mutations': 1},
                      'passed': False, 'reason': 'partial static evidence; whole firmware equivalence not established'}, indent=2))
    return 1

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as e:
        print(json.dumps({'local_checks': False, 'passed': False, 'error': str(e)}))
        sys.exit(1)
