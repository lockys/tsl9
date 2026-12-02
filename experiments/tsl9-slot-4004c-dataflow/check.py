"""Fixed-image, bounded instruction witnesses; no target execution."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCAN = ROOT / 'experiments/tsl9-slot-4004c-raw-scan/scan.py'
spec = importlib.util.spec_from_file_location('raw_scan', SCAN)
scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)
IMAGE = scan.DIR / scan.IMAGES['APP'][0]
BASE = 0x8000
DIGEST = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# Each row is one instruction, with interpretation recorded in README.
WINDOWS = {
    0x9e84: ['b7070400','fc47','0111','b7850708','06ce','0a85','938505b0',
             '2146','8297','f240','0245','9245','0561','8280'],
    0x142fc: ['93844105'],
    0x1432e: ['37090400','8327c904','8840','4146','93058401','8297',
              '8840','8327c904','4146','9305b403','13050506','8297','efe07fde'],
}


def check_windows(data):
    rows = []
    for start, instructions in WINDOWS.items():
        pc = start
        for encoded in instructions:
            raw = bytes.fromhex(encoded)
            off = pc - BASE
            if off < 0 or data[off:off + len(raw)] != raw:
                raise ValueError('instruction mismatch at 0x%x' % pc)
            rows.append({'pc': hex(pc), 'bytes': encoded})
            pc += len(raw)
    return rows


def audit(data):
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('image digest mismatch')
    rows = check_windows(data)
    candidates = {(int(x['lui'], 16), int(x['load'], 16))
                  for x in scan.scan(data, BASE)}
    selected = {(0x9e84, 0x9e88), (0x1432e, 0x14332), (0x1432e, 0x14342)}
    if not selected <= candidates:
        raise ValueError('selected raw-scan candidates missing')
    return {'sha256': DIGEST, 'range': [hex(BASE), hex(BASE + len(data))],
            'selected_scan_pairs': [[hex(a), hex(b)] for a, b in sorted(selected)],
            'witnesses': rows, 'target_executed': False, 'hardware_validated': False}


if __name__ == '__main__':
    print(json.dumps(audit(IMAGE.read_bytes()), indent=2))
