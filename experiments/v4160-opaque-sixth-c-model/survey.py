"""Read-only linear static survey. This is not a control-flow proof or emulator."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
FW = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
R2 = Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, START, END = 0x8000, 0x14056, 0x14c8a
EXISTING_ANCHORS = (0x14774, 0x14800, 0x14a96, 0x1441c, 0x149fc, 0x14a40)


def survey():
    data = FW.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != 76800 or digest != SHA:
        raise ValueError('reference length/SHA mismatch')
    window = data[START-BASE:END-BASE]
    if len(window) != END-START:
        raise ValueError('window truncated')
    print('reference SHA256:', digest)
    print('window [%#x,%#x) bytes:' % (START, END), window.hex())
    p = subprocess.run([str(R2), '-q', '-a', 'riscv', '-b', '32', '-m', hex(BASE),
                        '-c', 'pDj %d @ %#x' % (END-START, START), str(FW)],
                       capture_output=True, text=True, check=True)
    rows = json.loads(p.stdout)
    pc = START
    for row in rows:
        raw = bytes.fromhex(row['bytes'])
        if row['addr'] != pc or row['size'] != len(raw) or pc + len(raw) > END:
            raise ValueError('noncontiguous or out-of-window disassembly at %#x' % pc)
        if data[pc-BASE:pc-BASE+len(raw)] != raw:
            raise ValueError('disassembly bytes mismatch at %#x' % pc)
        marker = ' EXISTING-ANCHOR' if pc in EXISTING_ANCHORS else ''
        print('%05x %-10s %-32s%s' % (pc, raw.hex(), row.get('opcode', '?'), marker))
        pc += len(raw)
    if pc != END:
        raise ValueError('disassembly ended at %#x' % pc)
    print('survey only: no verified model; overall=false')


if __name__ == '__main__':
    try:
        survey()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print('survey failed:', exc, file=sys.stderr)
    sys.exit(1)
