#!/usr/bin/env python3
"""Check static APP callsites and a separate, non-installed SDK candidate."""
import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SDK = ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
APP_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SDK_SHA = '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'
WINDOWS = {
    0x13f66: bytes.fromhex('0111a307c10085461306f10006ceeff09fbdf24005618280'),
    0x13b4c: bytes.fromhex('797126d2b7040400bc584ad04ece06d622d42a893685ae8932c636c482971dc5a246fc44b24536862a848297a2464a852286ce85ef407fed2285225403a38406b25092540259f24945610283b250225492540259f24945618280'),
    0x9b8e: bytes.fromhex('01114ac8370904008327090726ca4ec652c406ce22ccaa89130520402e8ab284829729c593d78400a30095002300f500b70502008327c9049105a6952a8413060040aa05090582974e852286d28593062040efe07fe72285624403238906f240d2444249b249224a05610283f2406244d2444249b249224a05618280'),
}
# Source mapping from the saved candidate copy analysis, not a device read.
CANDIDATE_BODY = bytes.fromhex('411126c24ac0b744024006c622c403a9c42023a604200f10000009e923a62421b240224492440249410182802a842105bd654205c18d4181c93b11c9fd572320050042a17ca123a624212105d1bf23a624210145f1b7')


def check_windows(app, sdk):
    for pc, expected in WINDOWS.items():
        if app[pc - 0x8000:pc - 0x8000 + len(expected)] != expected:
            raise ValueError(f'APP window {pc:#x} mismatch')
    if sdk[0x70:0x74] != bytes.fromhex('36020020'):
        raise ValueError('candidate slot mismatch')
    if sdk[0x4a6:0x4a6 + len(CANDIDATE_BODY)] != CANDIDATE_BODY:
        raise ValueError('candidate mapped body mismatch')


def verify(app, sdk):
    for data, size, digest in ((app, 76800, APP_SHA), (sdk, 191078, SDK_SHA)):
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('input size or SHA-256 mismatch')
    check_windows(app, sdk)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app', type=Path, default=APP)
    p.add_argument('--sdk', type=Path, default=SDK)
    args = p.parse_args()
    verify(args.app.read_bytes(), args.sdk.read_bytes())
    print('OK: pinned APP callsites and separate SDK candidate; installed binding unknown')


if __name__ == '__main__':
    main()
