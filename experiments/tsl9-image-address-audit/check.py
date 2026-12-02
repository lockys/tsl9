"""Offline address-coverage audit. Coverage is not resident identity or ABI proof."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
ENTRY = 0x40000


def covers(base, size, address, length):
    """Whether a nonempty 32-bit half-open mapping contains the whole request."""
    limit = 1 << 32
    if not (0 <= base < limit and 0 < size <= limit - base):
        raise ValueError('invalid image mapping')
    if not (0 <= address < limit and 0 < length <= limit - address):
        raise ValueError('invalid requested range')
    return base <= address and address + length <= base + size


def audit(path, expected_size, expected_hash, base):
    data = (ROOT / path).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != expected_size or digest != expected_hash:
        raise ValueError('source identity mismatch: ' + path)
    return {'path': path, 'sha256': digest, 'base': hex(base),
            'end_exclusive': hex(base + len(data)),
            'entry_4_bytes_covered': covers(base, len(data), ENTRY, 4)}


def main():
    sources = [
        audit('apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin', 76800,
              '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc', 0x8000),
        audit('apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin', 12288,
              '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb', 0x1000),
        audit('artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin', 76800,
              '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89', 0x8000),
    ]
    if any(row['entry_4_bytes_covered'] for row in sources):
        raise ValueError('unexpected resident coverage')
    print(json.dumps({'sources': sources, 'resident_provider_proved': False,
                      'installed_identity_proved': False, 'firmware_ready': False}, indent=2))


if __name__ == '__main__':
    main()
