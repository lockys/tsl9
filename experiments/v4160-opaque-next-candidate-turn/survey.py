"""Read-only, bounded disassembly survey; never executes target code."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
R2 = Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, START, END = 0x8000, 0x140ba, 0x140dc


def main():
    before = BIN.read_bytes()
    if len(before) != 76800 or hashlib.sha256(before).hexdigest() != SHA:
        raise ValueError('BIN identity mismatch')
    proc = subprocess.run([str(R2), '-q', '-a', 'riscv', '-b', '32', '-m', hex(BASE),
                           '-c', 'pDj %d @ %#x' % (END - START, START), str(BIN)],
                          capture_output=True, text=True, check=True)
    rows = json.loads(proc.stdout)
    pc = START
    for row in rows:
        raw = bytes.fromhex(row['bytes'])
        if (row['addr'] != pc or row['size'] != len(raw) or len(raw) not in (2, 4)
                or pc + len(raw) > END or raw != before[pc-BASE:pc-BASE+len(raw)]):
            raise ValueError('bad decoder row at %#x' % pc)
        print('%05x %s %s' % (pc, raw.hex(), row.get('opcode', '?')))
        pc += len(raw)
    if pc != END or BIN.read_bytes() != before:
        raise ValueError('truncated output or BIN changed')
    print(json.dumps({'survey_completed': True, 'model_checks_passed': False, 'passed': False}))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(json.dumps({'survey_completed': False, 'passed': False, 'error': str(exc)}), file=sys.stderr)
    sys.exit(1)
