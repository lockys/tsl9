"""Offline audit of two pinned APP reset initializer ranges; no target execution."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('startup_audit', HERE / 'verify-v1.py')
startup_audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(startup_audit)


def analyze(image, pin, reset):
    if hashlib.sha256(image).hexdigest() != startup_audit.PINS[pin]:
        raise ValueError('image digest mismatch: ' + pin)
    s = startup_audit.startup(image, reset)
    start, count = s['initializer_source'], s['initialized_bytes']
    offset = start - 0x8000
    if offset < 0 or offset + count > len(image):
        raise ValueError('initializer source outside exact image')
    data = image[offset:offset + count]
    words = struct.unpack('<' + 'I' * (count // 4), data)
    # Address-shaped values are observations, not proven pointers or dereferences.
    observations = []
    for i, value in enumerate(words):
        if 0x20000000 <= value < 0x20010000:
            region = 'candidate_ram'
        elif 0x40000 <= value < 0x80000:
            region = 'external_40000_window'
        elif 0x8000 <= value < 0x1ac00:
            region = 'app_image'
        else:
            continue
        observations.append({'source': start + 4 * i, 'destination': s['initial_gp'] + 4 * i,
                             'value': value, 'numeric_region': region})
    return {'startup': s, 'initializer_sha256': hashlib.sha256(data).hexdigest(),
            'address_shaped_words': observations}


def main():
    folder = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs'
    versions = [('current', 'ID-2966-V4.1.60-decoded.bin', 0x186aa),
                ('legacy', 'ID-2581-V4.1.00-decoded.bin', 0x183fe)]
    results = {name: analyze((folder / filename).read_bytes(), name, reset)
               for name, filename, reset in versions}
    print(json.dumps({'versions': results, 'limits': 'Numeric shapes only; not pointer types, live RAM, installed ROM or ABI.'}, indent=2))


if __name__ == '__main__':
    main()
