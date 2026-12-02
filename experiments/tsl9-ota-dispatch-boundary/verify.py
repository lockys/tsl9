#!/usr/bin/env python3
"""Check the dispatcher boundary against the local diagnostic image and ledger."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
image = (root / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin').read_bytes()
ledger = json.loads((root / 'analysis/v4160-core-flow-2026-10-20/initialization-review/entry-14c8a.json').read_text())
payload = json.loads((root / 'src/native/tx_candidate/full-image-payload.json').read_text())['ranges'][0]
carrier = bytes.fromhex(payload['hex'])
assert len(image) == 76800
assert hashlib.sha256(image).hexdigest() == '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89'
assert payload['start'] == 0x14056 and payload['end'] == 0x14c8a
assert hashlib.sha256(carrier).hexdigest() == payload['sha256']
assert image[0x14056-0x8000:0x14c8a-0x8000] == carrier
record = ledger['reachable_ranges'][0]
assert (record['start'], record['end_exclusive'], record['bytes']) == (0x14c8a, 0x14cc8, 62)
function = image[0x14c8a-0x8000:0x14cc8-0x8000]
assert hashlib.sha256(function).hexdigest() == record['sha256']
assert ledger['local_CFG_bounded_without_budget_cutoff'] and not ledger['budget_or_decode_limits']
assert ledger['exits'][0]['sourcePC'] == 0x14cc6 and ledger['exits'][0]['kind'] == 'return-via-ra'
mutated = bytearray(function)
mutated[0] ^= 1
assert hashlib.sha256(mutated).hexdigest() != record['sha256']
print('Boundary, image/ledger hashes and mutation control passed; no execution or independent provenance established.')
