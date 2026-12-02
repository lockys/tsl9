"""Bounded offline ID2966 version-gate and candidate byte evidence; no RV execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CANDIDATES = [
    ('v131', 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin', '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22', 0x6e6a0, b'CH32V20x_BLE_LIB_V1.31\0'),
    ('v140', 'analysis/wch-resident-candidate-2026-10-21/carrier/REFERENCE-CANDIDATE-ONLY-00040000-0006EC56.bin', 'b02cf8ec6829425a558887bd6bc10d28ae1f0e2e9e1850333f0bab6088e9e941', 0x6e890, b'CH32V20x_BLE_LIB_V1.40\0'),
]
# Exact contiguous instruction windows: reset, direct main path, caller, gate.
WINDOWS = {
    0x186aa: '97c1fe1f938161951781ff1f1301e194172500001305654a938501001386010863fac5008322050023a0550011059105e3eac5fe138501089745ff1f938565276377b500232005001105e36db5fefd42739002bc8d4273904280b72200009382828873a002309702ffff9382829293e2320073905230ef00a0029712ffff9382428e739012346f70120d73002030',
    0x9008: '411106c69124eff02f97b24001454101',
    0x9250: '411106c6eff0005eef00a07eef00014eef00d04eef90f0750531ef00500e',
    0x8e88: '011122cc370404003c44056606ce1306c6848145172500201305052f26ca8297ef00b133ef00b146',
    0x199e2: 'b70700209c471d71a2cc23a0f118370404005c5c485886ce55469715000093850512829711e101a0',
}
EXPECTED = b'CH32V20x_BLE_LIB_V1.3'

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def check_app(b):
    for pc, raw in WINDOWS.items():
        value = bytes.fromhex(raw)
        require(b[pc-0x8000:pc-0x8000+len(value)] == value, f'instruction window {pc:x}')
    require(b[0x1ab1c-0x8000:0x1ab32-0x8000] == EXPECTED + b'\0', 'app literal')

def check_candidate(b, ptr, marker):
    require(int.from_bytes(b[0x34:0x38], 'little') == ptr, 'version pointer slot')
    require(int.from_bytes(b[0x3c:0x40], 'little') == 0x20000442, 'comparator pointer slot')
    off = ptr - 0x40000
    require(off >= 0 and b[off:off+len(marker)] == marker, 'candidate marker')
    return b[off:off+21] == EXPECTED

def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError('negative fixture unexpectedly accepted')

def main():
    app = APP.read_bytes()
    require(len(app) == 76800 and hashlib.sha256(app).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'app identity')
    check_app(app)
    # Mutants hit semantic windows directly, without the enclosing image hash.
    for pc in (0x186ca, 0x1872c, 0x18730, 0x900c, 0x9268, 0x8ea8, 0x199f4, 0x199f6, 0x199fa, 0x199fc, 0x19a00, 0x19a04, 0x19a06, 0x19a08, 0x1ab1c):
        changed = bytearray(app); changed[pc-0x8000] ^= 1
        reject(check_app, changed)
    results = {}
    for name, path, sha, ptr, marker in CANDIDATES:
        b = (ROOT / path).read_bytes()
        require(hashlib.sha256(b).hexdigest() == sha, name + ' identity')
        results[name] = check_candidate(b, ptr, marker)
        for offset in (0x34, 0x3c, ptr-0x40000+20):
            changed = bytearray(b); changed[offset] ^= 1
            reject(check_candidate, changed, ptr, marker)
    require(results == {'v131': True, 'v140': False}, 'prefix comparison')
    require(EXPECTED == b'CH32V20x_BLE_LIB_V1.31'[:21], '21 byte comparison')
    require(EXPECTED + b'\0' != b'CH32V20x_BLE_LIB_V1.31'[:22], '22 byte distinction')
    print(json.dumps({'passed': True, 'candidate_prefix_matches': results, 'window_mutations_rejected': 15, 'candidate_mutations_rejected': 6, 'target_execution': False, 'hardware': False}, indent=2))

if __name__ == '__main__':
    main()
