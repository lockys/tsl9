"""Pinned offline instruction witnesses; this does not execute or build firmware."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'experiments/tsl9-memory-rom-contract/verify-v1.py'
spec = importlib.util.spec_from_file_location('startup', P)
startup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(startup)
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BASE = 0x8000
# Exact instruction sequences, independently compared to the pinned vendor image.
SITES = {
    0x1494c: ('b7070400fc4793052400130531038297835701031307f07f',
              'a0=sp+51; a1=s0+2; a2 not established in this window'),
    0x14b08: ('13870106b70704000843fc4713060010a2858297',
              'a0=word[gp+96]; a1=s0; a2=256'),
}


def check_window(image, pc, expected):
    raw = bytes.fromhex(expected)
    offset = pc - BASE
    if offset < 0 or offset + len(raw) > len(image) or image[offset:offset + len(raw)] != raw:
        raise ValueError('instruction witness mismatch at 0x%x' % pc)
    return raw.hex()


def audit(image):
    digest = hashlib.sha256(image).hexdigest()
    if digest != startup.PINS['current']:
        raise ValueError('image digest mismatch')
    state = startup.startup(image, 0x186aa)
    target = startup.jal(image, 0x18730, 0)
    if target != 0x40000:
        raise ValueError('resident transfer mismatch')
    sites = []
    for pc, (expected, args) in SITES.items():
        sites.append({'pc': hex(pc), 'bytes': check_window(image, pc, expected),
                      'indirect_load_address': '0x4004c', 'arguments_at_call': args})
    return {'image_sha256': digest, 'mapped_image': ['0x8000', hex(BASE + len(image))],
            'reset_direct_jump': {'pc': '0x18730', 'rd': 'zero', 'target': hex(target)},
            'initializer': state, 'callsites': sites,
            'limits': 'Static witnesses only; 0x4004c contains an unknown runtime word. No ownership, function identity, ABI, execution or flash safety established.'}


if __name__ == '__main__':
    print(json.dumps(audit(IMAGE.read_bytes()), indent=2))
