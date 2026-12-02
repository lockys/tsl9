"""Offline byte anchors for one recorded instruction window; not an emulator."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'analysis/settings-state-inputs-2026-10-25/evidence.json'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EVIDENCE_SHA256 = 'e747ee3a288bc424015e5291b2aa7c37f73d334141b4b426bad63e2d6025f5d0'
BIN_SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
# Recorded instruction starts, including the complete instruction starting at d02c.
ROWS = (
    (0xcff4, '03457400', 'lbu a0, 7(s0)'),
    (0xcff8, 'efd04f81', 'jal ra, 0xa00c'),
    (0xcffc, '03457400', 'lbu a0, 7(s0)'),
    (0xd000, '97f7ff1f', 'auipc a5, 0x1ffff'),
    (0xd004, '83c757f4', 'lbu a5, -187(a5)'),
    (0xd008, '638ca702', 'beq a5, a0, 0xd040'),
    (0xd00c, '97f7ff1f', 'auipc a5, 0x1ffff'),
    (0xd010, 'a38ca7f2', 'sb a0, -199(a5)'),
    (0xd014, '17f7ff1f', 'auipc a4, 0x1ffff'),
    (0xd018, '034707f3', 'lbu a4, -208(a4)'),
    (0xd01c, '9147', 'li a5, 4'),
    (0xd01e, '6314f700', 'bne a4, a5, 0xd026'),
    (0xd022, 'ef20b01c', 'jal ra, 0xf9ec'),
    (0xd026, '2244', 'lw s0, 8(sp)'),
    (0xd028, 'b240', 'lw ra, 12(sp)'),
    (0xd02a, '4101', 'addi sp, sp, 16'),
    (0xd02c, '6f603042', 'j 0x13c4e'),
)


def read_bounded(path, limit):
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('input exceeds size limit')
    return data


def verify(evidence_path=EVIDENCE, bin_path=BIN):
    evidence_raw = read_bounded(evidence_path, 1024 * 1024)
    image = read_bounded(bin_path, 76800)
    if hashlib.sha256(evidence_raw).hexdigest() != EVIDENCE_SHA256:
        raise ValueError('evidence pin mismatch')
    if len(image) != 76800 or hashlib.sha256(image).hexdigest() != BIN_SHA256:
        raise ValueError('BIN pin mismatch')
    evidence = json.loads(evidence_raw)
    if (evidence['nominal_image_base'] != BASE or
            evidence['firmware_sha256'] != BIN_SHA256 or
            evidence['firmware'] != BIN.relative_to(ROOT).as_posix()):
        raise ValueError('evidence metadata mismatch')
    functions = [f for f in evidence['selected_functions']
                 if f['name'] == 'tsl9_feature_external_cf96']
    if len(functions) != 1:
        raise ValueError('evidence function mismatch')
    operations = [op for op in functions[0]['operations'] if 0xcff4 <= op['addr'] <= 0xd02c]
    if len(operations) != len(ROWS):
        raise ValueError('evidence instruction count mismatch')
    next_pc = 0xcff4
    for op, (pc, raw, disasm) in zip(operations, ROWS):
        encoded = bytes.fromhex(raw)
        if pc != next_pc or (op['addr'], op['bytes'], op['size'], op['disasm']) != (pc, raw, len(encoded), disasm):
            raise ValueError(f'evidence instruction mismatch at 0x{pc:x}')
        if image[pc - BASE:pc - BASE + len(encoded)] != encoded:
            raise ValueError(f'BIN instruction mismatch at 0x{pc:x}')
        next_pc += len(encoded)
    if next_pc != 0xd030:
        raise ValueError('window boundary mismatch')
    return len(ROWS)


def main():
    count = verify()
    print(f'OK: {count} recorded instructions, 0xcff4..0xd02f; pinned evidence and BIN match')


if __name__ == '__main__':
    main()
