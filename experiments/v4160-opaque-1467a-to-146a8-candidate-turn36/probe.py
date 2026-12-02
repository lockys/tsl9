"""Bounded static evidence only; no C or target execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = 'src/native/receive/ota_dispatch_1467a.inc'
CANDIDATE = 'experiments/v4160-opaque-1467a-to-146a8-candidate-turn36/candidate.c'
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        SOURCE: '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35',
        CANDIDATE: '8912770af7dffd222f452c8fdf0c9d52b04713251b8be0edf8d99336513bec70'}
WINDOW = bytes.fromhex('8346610221478547639ae6008347d1020347c102a207d98f93f7f73f1647b706fcff9386f60f758fa207d98fbec2ef803fe4')
LINES = ('lbu a3, 38(sp)', 'c.li a4, 8', 'c.li a5, 1',
         'bne a3, a4, .Ldispatch20+0x1c', 'lbu a5, 45(sp)',
         'lbu a4, 44(sp)', 'c.slli a5, 8', 'c.or a5, a4',
         'andi a5, a5, 1023', 'c.lwsp a4, 68(sp)',
         'lui a3, 0xfffc0', 'addi a3, a3, 255', 'c.and a4, a3',
         'c.slli a5, 8', 'c.or a5, a4', 'c.swsp a5, 68(sp)',
         'jal ra, tsl9_dispatch20_leaf_d4ea')

def check(ok, message):
    if not ok:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def guard_window(data):
    check(data == WINDOW, 'window mismatch')

def guard_source(data):
    marker = ''.join('        "' + line + r'\n"' + '\n' for line in LINES).encode('ascii')
    check(data.count(marker) == 1, 'source sequence mismatch')

def guard_candidate(data):
    check(data.count(b'(uintmax_t)a5 << 8') == 2, 'shift cast mismatch')
    check(b'#if CHAR_BIT != 8' in data, 'byte width mismatch')

def evaluate():
    snapshots, errors = {}, []
    count = 0
    try:
        for name, pin in PINS.items():
            pre = (ROOT / name).read_bytes()
            check(digest(pre) == pin, 'pre pin: ' + name)
            snapshot = (ROOT / name).read_bytes()
            check(digest(snapshot) == pin and snapshot == pre, 'snapshot pin: ' + name)
            snapshots[name] = snapshot
        raw = snapshots[BIN][0x1467a-0x8000:0x146ac-0x8000]
        guard_window(raw)
        guard_source(snapshots[SOURCE])
        guard_candidate(snapshots[CANDIDATE])
        # Independently recover the B immediate from the actual instruction.
        b = int.from_bytes(raw[8:12], 'little')
        imm = ((b >> 31 & 1) << 12 | (b >> 7 & 1) << 11 |
               (b >> 25 & 63) << 5 | (b >> 8 & 15) << 1)
        if imm & 0x1000:
            imm -= 0x2000
        check((b & 127, b >> 12 & 7, b >> 15 & 31, b >> 20 & 31, imm) ==
              (0x63, 1, 13, 14, 20), 'branch fields')
        check(0x14682 + imm == 0x14696, 'branch destination')
        for i in range(len(raw)):
            for bit in range(8):
                changed = bytearray(raw)
                changed[i] ^= 1 << bit
                try:
                    guard_window(changed)
                except ValueError as e:
                    check(str(e) == 'window mismatch', 'unexpected negative failure')
                    count += 1
                else:
                    raise ValueError('window mutation accepted')
        for name, old, new, guard, expected in (
            (SOURCE, b'lbu a3, 38(sp)', b'lbu a3, 39(sp)', guard_source, 'source sequence mismatch'),
            (CANDIDATE, b'(uintmax_t)a5 << 8', b'(uint32_t)a5 << 8', guard_candidate, 'shift cast mismatch')):
            actual = snapshots[name]
            check(old in actual, 'negative fixture missing')
            changed = actual.replace(old, new, 1)
            check(changed != actual, 'negative fixture unchanged')
            try:
                guard(changed)
            except ValueError as e:
                check(str(e) == expected, 'unexpected negative failure')
            else:
                raise ValueError('source mutation accepted: ' + name)
    except Exception as e:
        errors.append(type(e).__name__ + ': ' + str(e))
    # Always attempt all postchecks, including after unexpected failures.
    for name, pin in PINS.items():
        try:
            post = (ROOT / name).read_bytes()
            check(digest(post) == pin and post == snapshots.get(name), 'post pin: ' + name)
        except Exception as e:
            errors.append(type(e).__name__ + ': ' + str(e))
    return {'passed': False, 'bounded_static_checks_passed': not errors,
            'window_bit_flips_rejected': count, 'errors': errors}

if __name__ == '__main__':
    print(json.dumps(evaluate(), indent=2))
    raise SystemExit(1)
