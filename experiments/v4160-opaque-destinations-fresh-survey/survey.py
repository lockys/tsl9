import hashlib
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
R2 = r'C:\Users\locky\Tools\radare2\bin\r2.exe'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = [(0x1453e, 6), (0x1454a, 16), (0x14576, 14), (0x145a0, 27), (0x1473e, 5), (0x14748, 12)]

def main():
    before = BIN.read_bytes()
    if len(before) != 76800 or hashlib.sha256(before).hexdigest() != PIN:
        raise ValueError('reference identity mismatch')
    print(json.dumps({'sha256': PIN, 'base': '0x8000', 'length': len(before)}))
    for pc, count in WINDOWS:
        print('\n--- start %05x, %d instructions ---' % (pc, count))
        p = subprocess.run([R2, '-q', '-a', 'riscv', '-b', '32', '-m', '0x8000', '-c', 'e scr.color=0; pd %d @ 0x%x' % (count, pc), str(BIN)], capture_output=True, text=True, check=True)
        print(p.stdout, end='')
        if p.stderr.strip():
            print('r2 stderr:', p.stderr, file=sys.stderr)
    if BIN.read_bytes() != before:
        raise ValueError('reference changed during survey')
    print(json.dumps({'survey_completed': True, 'model_checks_passed': False, 'passed': False}))
    return 1

if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print(json.dumps({'survey_completed': False, 'passed': False, 'error': str(e)}), file=sys.stderr)
        sys.exit(1)
