"""Static byte/field and exact-source checks; never execute C or ISA."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FILES = {
    'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
    'src/native/receive/ota_entry_14056.inc': '33be2af04d9e54520c8b748c9a5d3efe66b1948fb7c3aa5483a933c605348e10',
    'src/native/receive/ota_more_140a6.inc': '5557ff264c35c06cbcb105c35bc99ba8365102d9e7f8d9c58fcfbe31608580b9',
    'experiments/v4160-14062-entry-dataflow-turn57/candidate.c': '38aaa8f0eccb5463565fe48b122b822452b4eedb8244316bd1799b924e121923',
    'experiments/v4160-140a6-branch-candidate-turn58/candidate.c': '329fe357440b66cb4413e9aa0a8547e71add0f23bdd8e086e16520b12f808c40',
    'experiments/v4160-14062-140a6-dispatch-contract-turn59/candidate.c': 'f550f9d4b87f68e151a4b9b29e4662d13de3f66bbee935db0d24f2cd642bdbd7',
}
BIN, *_, CANDIDATE = FILES
BASE = 0x8000
WINDOWS = {
    0x14056: bytes.fromhex('31 71 22 dd 26 db 4a d9 06 df 4e d7 93 07 50 05 aa 84 32 84 36 89 63 81 f5 02 63 eb b7 02 93 07 50 04 63 8b f5 00 63 ef f5 02 93 87 e5 fa 93 f7 f7 0f 05 47 63 68 f7 02 ca 86 22 86 26 85 ef 50 7f bb'),
    0x140a6: bytes.fromhex('93 07 80 0a 63 8c f5 06 63 e7 b7 02 93 07 70 05 e3 8c f5 fc'),
}
EXPECTED = {
    0x1406c: ('b', 0, 11, 15, 0x1408e),
    0x14070: ('b', 6, 15, 11, 0x140a6),
    0x14078: ('b', 0, 11, 15, 0x1408e),
    0x1407c: ('b', 6, 11, 15, 0x140ba),
    0x1408a: ('b', 6, 14, 15, 0x140ba),
    0x14094: ('j', 1, 0x9c4a),
    0x140a6: ('i', 15, 0, 168),
    0x140aa: ('b', 0, 11, 15, 0x14122),
    0x140ae: ('b', 6, 15, 11, 0x140dc),
    0x140b2: ('i', 15, 0, 87),
    0x140b6: ('b', 0, 11, 15, 0x1408e),
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def decode(pc, raw):
    require(len(raw) == 4, 'instruction length')
    w = int.from_bytes(raw, 'little')
    op = w & 127
    if op == 0x63:
        imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
        return ('b', (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31, pc + signed(imm, 13))
    if op == 0x6f:
        imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
        return ('j', (w >> 7) & 31, pc + signed(imm, 21))
    if op == 0x13:
        require((w >> 12) & 7 == 0, 'not ADDI')
        return ('i', (w >> 7) & 31, (w >> 15) & 31, signed(w >> 20, 12))
    raise ValueError('unsupported opcode')

def candidate_guard(data):
    require(b'\\' not in data and b'??' not in data and b'\r' not in data, 'translation phase hazard')
    require(sha(data) == FILES[CANDIDATE], 'candidate source delta')

def snapshot():
    hashes, errors = {}, {}
    for name in FILES:
        try:
            hashes[name] = sha((ROOT / name).read_bytes())
        except OSError as exc:
            hashes[name] = None
            errors[name] = str(exc)
    return hashes, errors

def run_checks():
    image = (ROOT / BIN).read_bytes()
    require(sha(image) == FILES[BIN], 'BIN changed after snapshot')
    for start, pin in WINDOWS.items():
        require(image[start-BASE:start-BASE+len(pin)] == pin, 'window identity')
    count = 0
    for pc, expected in EXPECTED.items():
        raw = image[pc-BASE:pc-BASE+4]
        require(decode(pc, raw) == expected, 'decoded fields at %x' % pc)
        for bit in range(32):
            mutated = bytearray(raw)
            mutated[bit // 8] ^= 1 << (bit % 8)
            try:
                result = decode(pc, mutated)  # deliberately bypass identity/hash
            except ValueError:
                pass
            else:
                require(result != expected, 'decoder mutation accepted')
            count += 1
    c = (ROOT / CANDIDATE).read_bytes()
    candidate_guard(c)
    edits = [(b'a1 > 0x55u', b'a1 < 0x55u'),
             (b'EDGE_14122;', b'EDGE_140BA;'),
             (b'0xffu', b'0xffffu'),
             (b'/* Bounded', b'// \\\n/* Bounded')]
    for old, new in edits:
        require(old in c, 'mutation missing')
        try:
            candidate_guard(c.replace(old, new, 1))
        except ValueError:
            continue
        raise ValueError('candidate mutation accepted')
    return {'decoder_bit_mutations': count, 'candidate_mutations': len(edits)}

def main():
    before, pre_errors = snapshot()
    error, counts = None, None
    try:
        require(not pre_errors, 'pre-snapshot read failure')
        require(before == FILES, 'input pin mismatch')
        counts = run_checks()
    except Exception as exc:
        error = str(exc) or type(exc).__name__
    finally:
        after, post_errors = snapshot()
    if post_errors or before != after or after != FILES:
        error = (error + '; ' if error else '') + 'post-snapshot mismatch or read failure'
    report = {'local_checks': error is None, 'passed': False,
              'reason': 'bounded static evidence, not full equivalence',
              'snapshot_pre': before, 'snapshot_post': after,
              'snapshot_errors_pre': pre_errors, 'snapshot_errors_post': post_errors}
    if error:
        report['error'] = error
    else:
        report['negatives'] = counts
        report['decoded'] = {hex(k): v for k, v in EXPECTED.items()}
    print(json.dumps(report, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
