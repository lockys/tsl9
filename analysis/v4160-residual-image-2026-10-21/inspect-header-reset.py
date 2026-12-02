"""Offline source proof; numeric layout and instruction decoding, no target run."""
from pathlib import Path
import argparse, hashlib, json, runpy

HERE = Path(__file__).resolve().parent
W = HERE.parents[1]
ROOT = W / 'experiments/tsl9-v4160-startup'
MODEL = W / 'experiments/tsl9-v4160-reset-contract'
FIRMWARE = W / 'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BASELINE = ROOT / 'build/data-anchor-extension-ffd4a69b972f49c49ac160191624e4ba/gatt-ingress-verification.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def inspect():
    assert sha(FIRMWARE) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    assert sha(BASELINE) == '8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852'
    raw = FIRMWARE.read_bytes()
    assert len(raw) == 76800
    word = int.from_bytes(raw[:4], 'little')
    assert word & 0x7f == 0x6f and (word >> 7) & 31 == 0
    imm = ((word >> 31) << 20) | (((word >> 12) & 255) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 1023) << 1)
    if imm & (1 << 20): imm -= 1 << 21
    assert 0x8000 + imm == 0x186aa
    assert raw[4:52] == bytes.fromhex('13000000') * 12
    assert raw[52:56] == bytes.fromhex('73001000')
    source_map = json.loads((MODEL / 'source-map.json').read_bytes())
    assert source_map['firmware_sha256'] == sha(FIRMWARE)
    for r in source_map['source_ranges']:
        part = raw[r['address'] - 0x8000:r['address'] - 0x8000 + r['bytes']]
        assert len(part) == r['bytes'] and hashlib.sha256(part).hexdigest() == r['sha256']
    receipt = json.loads(BASELINE.read_bytes())
    ELF = runpy.run_path(str(ROOT / 'verify.py'))['ELF']
    placements = receipt['allocations']
    per_mode = {}
    for mode in ('c', 'cpp'):
        witness_path = BASELINE.parent / mode / 'ADDRESS-WITNESS-ONLY.elf'
        assert sha(witness_path) == receipt['modes'][mode]['numeric_witness_sha256']
        elf = ELF(witness_path)
        selected = []
        for address, count in [(0x8000, 4), (0x186aa, 138), (0x1ab60, 128)]:
            # These exact ranges are already stored; this proof adds no filler.
            domains = [(n, s) for n, s in placements.items() if s['originalVA'] <= address and address + count <= s['originalVA'] + s['bytes'] and s['kind'] != 'RAM']
            assert len(domains) == 1, (address, domains)
            name, allocation = domains[0]
            section = elf.byname[name]
            offset = address - allocation['originalVA']
            assert section['address'] == allocation['originalVA']
            assert section['data'][offset:offset + count] == raw[address - 0x8000:address - 0x8000 + count]
            selected.append(dict(address=address, bytes=count, section=name))
        assert not any(s['originalVA'] < 0x8038 and 0x8004 < s['originalVA'] + s['bytes'] for s in placements.values())
        per_mode[mode] = dict(witness_sha256=sha(witness_path), existing_source_ranges=selected, uncovered_header_gap_bytes=52)
    return dict(schema='ID2966-header-reset-source-proof-v1', passed=True,
                firmware_sha256=sha(FIRMWARE), baseline_receipt_sha256=sha(BASELINE),
                model_source_map_sha256=sha(MODEL / 'source-map.json'),
                entry=dict(address=0x8000, opcode_hex=raw[:4].hex(), instruction='JAL x0', target=0x186aa),
                skipped_gap=dict(start=0x8004, end_exclusive=0x8038, bytes=52,
                                 sha256=hashlib.sha256(raw[4:56]).hexdigest(),
                                 nop32_count=12, ebreak_address=0x8034,
                                 normal_entry_skips_gap=True, arbitrary_indirect_ingress_excluded=False,
                                 newly_allocated=False, safe_to_omit_from_flash_image_proved=False),
                modes=per_mode, original_executed=False, hardware=False, network=False,
                native_BIN=False, OTA_ready=False)


def main():
    p = argparse.ArgumentParser(); p.add_argument('--check', action='store_true'); a = p.parse_args()
    result = inspect(); data = (json.dumps(result, indent=2) + '\n').encode()
    out = HERE / 'header-reset-source-proof.json'
    if a.check: assert out.read_bytes() == data
    else:
        with out.open('xb') as f: f.write(data)
    print(json.dumps(dict(passed=True, path=str(out), sha256=sha(out), check=a.check)))


if __name__ == '__main__': main()
