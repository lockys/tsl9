"""Offline, bounded instruction-witness for the 1ab44 carrier; no target execution."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIRMWARE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
# Complete selected reset copy and the two consecutive reader instructions.
WITNESSES = {
    0x186aa: '97c1fe1f938161951781ff1f1301e194172500001305654a938501001386010863fac5008322050023a0550011059105e3eac5fe',
    0x88ca: '13870100585303570700e317e8fc',
    0x1ab44: 'f1ff0000',
    0x1ab84: '44ab0100',
}


def verify(image, pin=True):
    if len(image) != 76800 or (pin and hashlib.sha256(image).hexdigest() != SHA256):
        raise ValueError('wrong APP identity')
    def at(address, size):
        return image[address - BASE:address - BASE + size]
    for address, expected in WITNESSES.items():
        if at(address, len(bytes.fromhex(expected))) != bytes.fromhex(expected):
            raise ValueError(f'witness changed at {address:#x}')
    # AUIPC/ADDI at 186aa and 186ba, with signed I immediates.
    def pair(pc):
        hi = int.from_bytes(at(pc, 4), 'little')
        lo = int.from_bytes(at(pc + 4, 4), 'little')
        imm = lo >> 20
        return (pc + (hi & 0xfffff000) + (imm - 4096 if imm & 2048 else imm)) & 0xffffffff
    gp, source = pair(0x186aa), pair(0x186ba)
    if (gp, source) != (0x20004000, 0x1ab60):
        raise ValueError('address calculation')
    # Exact checked instructions implement LW/SW then +4 and unsigned loop.
    pairs = [(source + i, gp + i) for i in range(0, 128, 4)]
    src = next(s for s, d in pairs if d == gp + 36)
    pointer = int.from_bytes(at(src, 4), 'little')
    if src != 0x1ab84 or pointer != 0x1ab44:
        raise ValueError('copied pointer')
    value = int.from_bytes(at(pointer, 2), 'little')
    if value != 0xfff1:
        raise ValueError('read value')
    return {'copy_source': [source, source + 128], 'copy_destination': [gp, gp + 128],
            'pointer_word': hex(src), 'conditional_read': [pointer, pointer + 2], 'value': hex(value)}


def negative_tests(image):
    # Disable only the whole-image pin so each local invariant itself must reject.
    for address in (0x186ba, 0x186c6, 0x186ce, 0x186d2, 0x186d6, 0x186da,
                    0x88ca, 0x88ce, 0x88d0, 0x1ab84, 0x1ab44, 0x1ab46):
        changed = bytearray(image)
        changed[address - BASE] ^= 1
        try:
            verify(changed, pin=False)
        except ValueError:
            continue
        raise AssertionError(f'mutation accepted at {address:#x}')
    changed = bytearray(image)
    changed[0] ^= 1
    try:
        verify(changed)
    except ValueError:
        return
    raise AssertionError('identity mutation accepted')


if __name__ == '__main__':
    image = FIRMWARE.read_bytes()
    print(verify(image))
    negative_tests(image)
    print('13 mutation tests rejected; no firmware execution')
