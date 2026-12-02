"""Offline, source-bound verification of the helper's three conditional Xwchc loads."""
import copy
import hashlib
import importlib.util
from pathlib import Path

import helper_reference as ref

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'analysis/wch-resident-candidate-2026-10-21/instruction-reference'
spec = importlib.util.spec_from_file_location('xwchc_profile', SOURCE / 'check-profile.py')
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)

# Fixed independently of the listing and of the decoder under test.
TARGETS = {
    0x6df48: ('1823', 'qk.c.lbu a4, 0(a4)', 14, 14),
    0x6dffc: ('1423', 'qk.c.lbu a3, 0(a4)', 13, 14),
    0x6e09a: ('9823', 'qk.c.lbu a4, 0(a5)', 14, 15),
}


def verify_source(name, data):
    if hashlib.sha256(data).hexdigest() != profile.PINS[name]['sha256']:
        raise ValueError('source identity changed: ' + name)


def verify_row(pc, row, image_bytes):
    raw, text, rd, rs1 = TARGETS[pc]
    if (row['addr'] != pc or row['size'] != 2 or row['bytes'] != raw
            or row['opcode'] != text or image_bytes != bytes.fromhex(raw)):
        raise ValueError('target listing or image changed')
    try:
        decoded = profile.decode_lbu(int.from_bytes(image_bytes, 'little'), profile.PROFILE)
    except ValueError as exc:
        raise ValueError('target is not Xwchc LBU') from exc
    if decoded != {'mnemonic': 'qk.c.lbu', 'rd': rd, 'rs1': rs1, 'imm': 0}:
        raise ValueError('target operands changed')


def must_reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('mutation accepted')


def main():
    # Verifies exact original TableGen lines, inherited format/register definitions,
    # and seven literal assembler test vectors, as well as source identities.
    profile.derive()
    for name in profile.PINS:
        data = (SOURCE / name).read_bytes()
        verify_source(name, data)
        mutant = bytearray(data)
        mutant[len(mutant) // 2] ^= 1
        must_reject(lambda: verify_source(name, mutant))
    program, _ = ref.load()  # pins image hash and checks every listing byte/boundary
    for pc, (raw, text, rd, rs1) in TARGETS.items():
        row = program[pc]
        data = bytes.fromhex(raw)  # ref.load has checked these against the image
        verify_row(pc, row, data)
        # Exercise the decoded meaning, not merely the literal-byte guard.
        expected = {'mnemonic': 'qk.c.lbu', 'rd': rd, 'rs1': rs1, 'imm': 0}
        for bit in range(16):
            word = int.from_bytes(data, 'little') ^ (1 << bit)
            try:
                decoded = profile.decode_lbu(word, profile.PROFILE)
            except ValueError:
                decoded = None
            if decoded == expected:
                raise AssertionError('bit mutation preserved target interpretation')
            mutated = word.to_bytes(2, 'little')
            must_reject(lambda: verify_row(pc, row, mutated))
        for field, value in (('opcode', 'qk.c.lbu a0, 0(a0)'), ('bytes', '0000'),
                             ('size', 4), ('addr', pc + 2)):
            mutant = copy.copy(row)
            mutant[field] = value
            must_reject(lambda: verify_row(pc, mutant, data))
        print(f'{pc:#x}: {raw} -> {text} (conditional Xwchc)')
    print('PASS: 7 source vectors; 48 bit, 12 listing, 4 source mutations rejected; no target execution')


if __name__ == '__main__':
    main()
