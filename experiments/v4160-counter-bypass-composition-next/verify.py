"""Offline bounded composition check, not a RISC-V emulator or device proof."""
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import sys

IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DIGEST = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# Independently transcribed from radare2 RV32 disassembly of the pinned image.
WINDOWS = {
    0x81ee: '17450020034575ce828017450020034525cf8280',
    0xa0d4: 'b7070400fc473146ce8548008297efe06f9183c7a10a6386a7102385a10a83c7010b85078d8b2388f10a',
    0xa114: 'a2470347a100a183bd8ba207d98f93877785c207c1831307200b636df70aefe0cf8b05479307807a6306e5028947630df50a83c7010b13971700971701009387a79fba9783d70700',
    0xa1e2: '83c7f10a9df7',
    0xa1f6: 'e39f07f0e5b7',
}


def check_image(data):
    if len(data) != 76800 or sha256(data).hexdigest() != DIGEST:
        raise ValueError('firmware size or SHA-256 mismatch')
    for address, expected in WINDOWS.items():
        value = bytes.fromhex(expected)
        if data[address - 0x8000:address - 0x8000 + len(value)] != value:
            raise ValueError(f'instruction window mismatch at {address:#x}')


@dataclass(frozen=True)
class State:
    # Values at return from the unknown indirect call, not function entry.
    gp_aa: int = 1
    leaf_beea: int = 1
    gp_af: int = 0
    counter: int = 4
    stack9: int = 7
    stack10: int = 0xa9
    leaf_bed5: int = 0
    indirect_returned: bool = True
    preserved_sp_gp: bool = True
    nonalias: bool = True
    stable_memory: bool = True


def evaluate(s):
    """Abstract selected instructions; other edges deliberately return inconclusive."""
    values = (s.gp_aa, s.leaf_beea, s.gp_af, s.counter, s.stack9, s.stack10, s.leaf_bed5)
    if any(not isinstance(x, int) or not 0 <= x <= 255 for x in values):
        raise ValueError('all memory inputs must be bytes')
    if not all((s.indirect_returned, s.preserved_sp_gp, s.nonalias, s.stable_memory)):
        return {'status': 'assumptions not established'}
    if s.gp_aa != s.leaf_beea:
        return {'status': 'outside modeled equal edge'}
    # a5 retains gp_aa from a0e6 across both branches.
    if s.gp_aa == 0 and s.gp_af == 0:
        return {'status': 'exit at a1e8'}
    x = ((s.stack9 & 15) << 8) | s.stack10
    if ((x - 1961) & 0xffff) > 178:
        return {'status': 'range exit'}
    if s.leaf_bed5 in (1, 2):
        return {'status': 'alternate selector'}
    address = (0xa14e + 0x11000 - 1542 + 2 * s.counter) & 0xffffffff
    return {'status': 'modeled read', 'address': address,
            'width': 2, 'outside_eight_byte_window': not (0x1ab48 <= address and address + 2 <= 0x1ab50),
            'counter': s.counter, 'x': x}


def main():
    try:
        check_image(IMAGE.read_bytes())
        result = evaluate(State())
        expected = {'status': 'modeled read', 'address': 0x1ab50, 'width': 2,
                    'outside_eight_byte_window': True, 'counter': 4, 'x': 0x7a9}
        if result != expected:
            raise ValueError(f'unexpected result: {result!r}')
        print('Pinned instruction windows verified; conditional abstract result:', result)
        print('Not a runtime or product-level bypass proof; see README.md')
        return 0
    except (OSError, ValueError) as exc:
        print(f'FAIL: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
