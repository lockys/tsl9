"""Recompute actual source-byte coverage of the current original-VA witnesses."""
from pathlib import Path
import argparse, hashlib, json, runpy

HERE = Path(__file__).resolve().parent
W = HERE.parents[1]
ROOT = W / 'experiments/tsl9-v4160-startup'
RECEIPT = ROOT / 'build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json'
RAW = W / 'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def inspect():
    assert sha(RECEIPT) == 'be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29'
    assert sha(RAW) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    r = json.loads(RECEIPT.read_bytes()); raw = RAW.read_bytes()
    assert r['passed'] and r['extension_name'] == 'residual-callbacks-original-VA-storage-with-ROM-and-callback-contracts-open'
    ELF = runpy.run_path(str(ROOT / 'verify.py'))['ELF']
    covered = bytearray(len(raw)); intervals = []
    for n, a in r['allocations'].items():
        if a['kind'] == 'RAM': continue
        off = a['originalVA'] - 0x8000; count = a['bytes']
        assert off >= 0 and count > 0 and off + count <= len(raw) and not any(covered[off:off + count])
        covered[off:off + count] = b'\1' * count
        intervals.append(dict(section=n, originalVA=a['originalVA'], bytes=count, kind=a['kind']))
    modes = {}
    for mode in ('c', 'cpp'):
        m = r['modes'][mode]; objp = Path(m['integrated_object']); wp = RECEIPT.parent / mode / 'ADDRESS-WITNESS-ONLY.elf'
        assert sha(objp) == m['integrated_sha256'] and sha(wp) == m['numeric_witness_sha256']
        obj = ELF(objp); witness = ELF(wp)
        for a in intervals:
            s = witness.byname[a['section']]; off = a['originalVA'] - 0x8000
            assert s['address'] == a['originalVA'] and s['size'] == a['bytes']
            assert s['data'] == raw[off:off + a['bytes']], a['section']
        actual_und = sorted(s['name'] for s in obj.symbols if s['index'] == 0 and s['name'])
        assert actual_und == sorted(m['undefined_symbols']) and len(actual_und) == 31 and m['strict_rejected']
        assert (m['code_bytes'], m['RO_bytes'], m['allocation_sections'], m['relocations']) == (70764, 3708, 640, 8107)
        modes[mode] = dict(integrated_object_sha256=sha(objp), numeric_witness_sha256=sha(wp),
                           all_code_RO_witness_bytes_match_source=True, actual_UND=actual_und,
                           allocation_sections=640, relocations=8107, strict_link_rejected=True)
    assert modes['c']['integrated_object_sha256'] == modes['cpp']['integrated_object_sha256']
    assert modes['c']['numeric_witness_sha256'] == modes['cpp']['numeric_witness_sha256']
    gaps = []; pos = 0
    while pos < len(raw):
        if covered[pos]: pos += 1; continue
        start = pos
        while pos < len(raw) and not covered[pos]: pos += 1
        gaps.append(dict(start=0x8000 + start, end_exclusive=0x8000 + pos, bytes=pos - start,
                         sha256=hashlib.sha256(raw[start:pos]).hexdigest()))
    assert sum(covered) == 74472 and len(gaps) == 23 and sum(g['bytes'] for g in gaps) == 2328
    return dict(schema='ID2966-residual-image-source-coverage-v1', passed=True,
                receipt_sha256=sha(RECEIPT), firmware_sha256=sha(RAW), source_bytes=len(raw),
                represented_code_RO_bytes=sum(covered), unallocated_source_bytes=2328,
                unallocated_ranges=gaps, modes=modes, source_byte_coverage_is_functionality_recovery_rate=False,
                physical_hardware_compatibility_proved=False, original_executed=False,
                network=False, hardware=False, native_BIN=False, OTA_ready=False)


def main():
    p = argparse.ArgumentParser(); p.add_argument('--check', action='store_true'); a = p.parse_args()
    data = (json.dumps(inspect(), indent=2) + '\n').encode(); out = HERE / 'current-image-coverage.json'
    if a.check: assert out.read_bytes() == data
    else:
        with out.open('xb') as f: f.write(data)
    print(json.dumps(dict(passed=True, path=str(out), sha256=sha(out), source_bytes_represented=74472, unallocated=2328, gaps=23, check=a.check)))


if __name__ == '__main__': main()
