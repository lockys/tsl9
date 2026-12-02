"""Conservative, conditional instruction-boundary check; no target execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/state_events.c'
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        SOURCE: 'c33e586aa7fd0eea2aef5367f3408675aa4615fc5e2d50d2243cc7a3350d55cf'}
BASE, ENTRY, CANDIDATE = 0x8000, 0x13a96, 0x13a9a
SOURCE_EVIDENCE = b'/* Original0x13A96-0x13A9E. */\nFRAME void tsl9_events_13a96(void)'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(path):
    return digest(path.read_bytes())


def jal(data, pc):
    if len(data) != 4:
        raise ValueError('truncated')
    w = int.from_bytes(data, 'little')
    if w & 0x7f != 0x6f:
        raise ValueError('not JAL')
    imm = ((w >> 31) << 20 | ((w >> 12) & 255) << 12 |
           ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1)
    if imm & 0x100000:
        imm -= 0x200000
    return {'pc': pc, 'bytes': data.hex(), 'op': 'jal', 'rd': (w >> 7) & 31,
            'immediate': imm, 'target': (pc + imm) & 0xffffffff}


def walk(data, base, entry, candidate):
    """Only the exact observed RV32 sb a0,41(sp) is supported before candidate."""
    if entry & 1 or candidate & 1 or entry < base or candidate < entry:
        raise ValueError('invalid range')
    pc, rows = entry, []
    while pc < candidate:
        off = pc - base
        if off + 2 > len(data):
            raise ValueError('truncated')
        half = int.from_bytes(data[off:off+2], 'little')
        # Fail closed on every unrecognized instruction, including all branches,
        # jumps, compressed instructions, reserved and longer encodings.
        if half & 3 != 3 or half & 0x1f == 0x1f or off + 4 > len(data):
            raise ValueError('unsupported or truncated')
        raw = data[off:off+4]
        if raw != bytes.fromhex('a304a102'):
            raise ValueError('unsupported or control transfer')
        if pc + 4 > candidate:
            raise ValueError('candidate inside instruction')
        rows.append({'pc': pc, 'bytes': raw.hex(), 'op': 'sb a0,41(sp)', 'size': 4})
        pc += 4
    return rows


def analyze(binary, source):
    if SOURCE_EVIDENCE not in source or b'.Levent_control_13a9a:' not in source:
        raise ValueError('source evidence missing')
    rows = walk(binary, BASE, ENTRY, CANDIDATE)
    call = jal(binary[CANDIDATE-BASE:CANDIDATE-BASE+4], CANDIDATE)
    if call != {'pc': 0x13a9a, 'bytes': 'ef901fa5', 'op': 'jal', 'rd': 1,
                'immediate': -26032, 'target': 0xd4ea}:
        raise ValueError('unexpected call')
    return {'passed': False, 'analysis_completed': True, 'base': BASE,
            'assumed_entry': ENTRY, 'entry_basis': 'reconstructed source function label; not an independently proven original entry',
            'instructions_before_candidate': rows, 'candidate': call,
            'boundary': 'conditional on assumed entry; unresolved as an independently proven original boundary',
            'reachability': 'unresolved'}


def main():
    failed = False
    before = {}
    result = None
    try:
        for path, pin in PINS.items():
            before[path] = snapshot(path)
            if before[path] != pin:
                raise ValueError('pre pin')
        inputs = {path: path.read_bytes() for path in PINS}
        if any(digest(inputs[path]) != pin for path, pin in PINS.items()):
            raise ValueError('input pin')
        result = analyze(inputs[BIN], inputs[SOURCE])
    except Exception:
        failed = True
    finally:
        for path, pin in PINS.items():
            try:
                if snapshot(path) != pin or before.get(path) != pin:
                    failed = True
            except Exception:
                failed = True
    if failed:
        print('input or analysis failed', file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
