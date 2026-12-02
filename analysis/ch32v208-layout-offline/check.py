"""Read-only, bounded geometry comparison; not a flashability test."""
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

def sha(data):
    return hashlib.sha256(data).hexdigest()

sdk = (HERE / 'wch-Link.ld').read_bytes()
assert sha(sdk) == '18609aa8a4242c951421648b8db3b5eee79856b61c654bdad56d7fde400aa95d'
for text in (b'FLASH-128K + RAM-64K', b'FLASH-144K + RAM-48K', b'FLASH-160K + RAM-32K', b'ORIGIN = 0x00000000, LENGTH = 64K', b'ORIGIN = 0x20000000, LENGTH = 20K'):
    assert text in sdk
boot = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2580-V1.0.00-decoded.bin'
assert boot.stat().st_size == 12288
assert sha(boot.read_bytes()) == '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'
app = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
assert app.stat().st_size == 76800
with app.open('rb') as f:
    first = f.read(1024)
    f.seek(0x186aa - 0x8000)
    reset = f.read(0x8a)
assert sha(first) == '90f03cc6687486011333937ddecd72767f464560f8039d66114ecf9e30250fe0'
assert sha(reset) == '9507502c874a03e2c64a28b186a1f56aba9e85c9989dbf0cc053dabc4045bb4d'
for flash_k, ram_k in ((128, 64), (144, 48), (160, 32)):
    flash_end = flash_k * 1024
    ram_end = 0x20000000 + ram_k * 1024
    print(f'{flash_k}/{ram_k} KiB: APP fits={0x1ac00 <= flash_end}, zero interval fits={0x2000c958 <= ram_end}, stack frame fits={0x20010000 <= ram_end}')
assert 0x2000c958 - (0x20000000 + 48 * 1024) == 2392
print('Pinned SDK, candidate BOOT and bounded APP windows checked; physical mapping and installed BOOT unknown.')
