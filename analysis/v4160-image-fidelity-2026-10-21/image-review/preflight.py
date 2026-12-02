"""Pre-integration static layout and tiny synthetic objcopy experiment only."""
import argparse
import hashlib
import json
import runpy
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
STAGE = W / 'exports/v4160-retained-data-stage.json'
SOURCE = W / 'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
READER = W / 'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
OBJCOPY = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/llvm-objcopy.exe')
SHA = lambda b: hashlib.sha256(b).hexdigest()
ENC = lambda j: (json.dumps(j, indent=2) + '\n').encode()
LOAD = lambda p: json.loads(Path(p).read_bytes())


def make_fixture(use_lma):
    """Data-only ELF32 EM_RISCV fixture. Its bytes are never executed."""
    names = b'\0.text.synthetic\0.rodata.synthetic\0.bss.synthetic\0.comment\0.shstrtab\0'
    sec_names = ['.text.synthetic', '.rodata.synthetic', '.bss.synthetic', '.comment', '.shstrtab']
    header = bytearray(52)
    phnum = 2 if use_lma else 0
    raw = header + bytes(32 * phnum)
    locations = []
    for data in [b'\x11\x12\x13\x14', b'\x81\x82\x83', b'METADATA-ONLY', names]:
        locations.append(len(raw)); raw += data
    shoff = (len(raw) + 3) & ~3
    raw += bytes(shoff - len(raw))
    text_addr, ro_addr = (0x8000, 0x8010) if use_lma else (0x8000, 0x8008)
    sections = [(0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (names.index(sec_names[0].encode()), 1, 6, text_addr, locations[0], 4, 0, 0, 1, 0),
                (names.index(sec_names[1].encode()), 1, 2, ro_addr, locations[1], 3, 0, 0, 1, 0),
                (names.index(sec_names[2].encode()), 8, 3, 0x20004000, 0, 16, 0, 0, 4, 0),
                (names.index(sec_names[3].encode()), 1, 0, 0, locations[2], len(b'METADATA-ONLY'), 0, 0, 1, 0),
                (names.index(sec_names[4].encode()), 3, 0, 0, locations[3], len(names), 0, 0, 1, 0)]
    for s in sections:
        raw += struct.pack('<10I', *s)
    raw[:16] = b'\x7fELF\x01\x01\x01' + bytes(9)
    struct.pack_into('<HHIIIIIHHHHHH', raw, 16, 2, 243, 1, text_addr, 52 if phnum else 0,
                     shoff, 0, 52, 32 if phnum else 0, phnum, 40, len(sections), 5)
    if use_lma:
        # Same VMA order but LMA spacing8 instead of16, proving the PADDR effect.
        for i, values in enumerate([(1, locations[0], text_addr, 0x6000, 4, 4, 5, 1),
                                    (1, locations[1], ro_addr, 0x6008, 3, 3, 4, 1)]):
            struct.pack_into('<8I', raw, 52 + 32 * i, *values)
    return bytes(raw)


def derive():
    stage = LOAD(STAGE); receipt = W / stage['receipt']
    assert SHA(receipt.read_bytes()) == stage['receipt_sha256'] == 'cbdd8d63e127be93558b8c6d441e2810ad05bf0b4375ec6b691a4b3e24055805'
    r = LOAD(receipt); mode = r['modes']['c']
    wp = Path(mode['integrated_object']).parent / 'ADDRESS-WITNESS-ONLY.elf'
    assert SHA(wp.read_bytes()) == stage['numeric_witness_sha256']
    assert SHA(READER.read_bytes()) == '735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
    reader = runpy.run_path(str(READER), run_name='metadata_reader_only')
    e = reader['elf'](wp); source = SOURCE.read_bytes()
    assert len(source) == 76800 and SHA(source) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    backed = [s for s in e['sections'] if s['flags'] & 2 and s['type'] != 8 and s['size']]
    bss = [s for s in e['sections'] if s['flags'] & 2 and s['type'] == 8 and s['size']]
    assert len(backed) == 680 and len(bss) == 1
    covered = {s['address'] + i for s in backed for i in range(s['size'])}
    holes = []
    for a in sorted(set(range(0x8000, 0x1AC00)) - covered):
        if holes and holes[-1][1] == a:
            holes[-1][1] += 1
        else:
            holes.append([a, a + 1])
    assert len(holes) == 10 and sum(b - a for a, b in holes) == 95
    phoff = struct.unpack_from('<I', e['raw'], 28)[0]
    entsize, count = struct.unpack_from('<HH', e['raw'], 42)
    ph = [struct.unpack_from('<8I', e['raw'], phoff + entsize * i) for i in range(count)]
    loads = [p for p in ph if p[0] == 1]
    gaps = []
    for a, b in holes:
        original = source[a - 0x8000:b - 0x8000]
        captured = {}
        for at in range(a, b):
            candidates = [p for p in loads if p[2] <= at < p[2] + p[4]]
            assert len(candidates) <= 1
            if candidates:
                p = candidates[0]; captured[at] = e['raw'][p[1] + at - p[2]]
        all_load = len(captured) == b - a
        blob = bytes(captured[x] for x in range(a, b)) if all_load else b''
        gaps.append(dict(start=a, end_exclusive=b, bytes=b - a, original_sha256=SHA(original),
                         original_nonzero_bytes=sum(x != 0 for x in original),
                         ALLOC_section_coverage_bytes=0, PT_LOAD_file_backed_bytes=len(captured),
                         full_PT_LOAD_bytes_equal_original=blob == original if all_load else None,
                         PT_LOAD_bytes_sha256=SHA(blob) if all_load else None,
                         objcopy_default_zero_bytes_would_equal_original=not any(original)))
    fixture_rows = []
    for name, lma in [('synthetic-sections', False), ('synthetic-LMA', True)]:
        p = HERE / 'scratch' / (name + '.elf'); out = p.with_suffix('.binary')
        assert p.read_bytes() == make_fixture(lma)
        expected = b'\x11\x12\x13\x14' + bytes(4) + b'\x81\x82\x83'
        assert out.read_bytes() == expected and len(expected) == 11
        fixture_rows.append(dict(input=p.relative_to(HERE).as_posix(), input_sha256=SHA(p.read_bytes()),
                                 output=out.relative_to(HERE).as_posix(), output_sha256=SHA(out.read_bytes()),
                                 output_bytes=11, synthetic_data_only=True,
                                 metadata_excluded=True, NOBITS_excluded=True,
                                 no_gap_fill_flag_used=True, implicit_hole_bytes='00000000',
                                 LMA_effect_checked=lma, never_executed=True))
    return dict(schema='ID2966-image-fidelity-preintegration-check-v1', passed=True, integration_pass=False,
                baseline_receipt=str(receipt), baseline_receipt_sha256=SHA(receipt.read_bytes()),
                baseline_witness=str(wp), baseline_witness_sha256=SHA(wp.read_bytes()),
                baseline_filebacked_ALLOC_sections=680, baseline_NOBITS_sections=1,
                baseline_source_unrepresented_bytes=95, baseline_source_gaps=gaps,
                baseline_LOADs=[dict(offset=p[1], VMA=p[2], PADDR=p[3], filesz=p[4], memsz=p[5], flags=p[6]) for p in loads],
                all_current_LOAD_VMA_equal_PADDR=all(p[2] == p[3] for p in loads),
                objcopy=str(OBJCOPY), objcopy_sha256=SHA(OBJCOPY.read_bytes()),
                version_receipt_sha256=SHA((HERE / 'scratch/objcopy-version.txt').read_bytes()),
                actual_host_objcopy_fixtures=fixture_rows, original_or_full_image_objcopy_performed=False,
                original_runtime_executed=False, emulation=False, network=False, ROOT_modified=False, D_modified=False,
                source_fidelity_implies_flash_validated_or_hardware_ready=False)


def main():
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--write', action='store_true'); g.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if args.write:
        assert not (HERE / 'final-audit.json').exists(), 'sealed scope is immutable'
        scratch = HERE / 'scratch'; scratch.mkdir(exist_ok=True)
        for name, lma in [('synthetic-sections', False), ('synthetic-LMA', True)]:
            p = scratch / (name + '.elf'); p.write_bytes(make_fixture(lma))
            subprocess.run([str(OBJCOPY), '-O', 'binary', str(p), str(p.with_suffix('.binary'))],
                           check=True, capture_output=True, timeout=20)
        v = subprocess.run([str(OBJCOPY), '--version'], check=True, capture_output=True, timeout=20)
        (scratch / 'objcopy-version.txt').write_bytes(v.stdout)
    result = derive(); p = HERE / 'preflight.json'
    if args.write:
        p.write_bytes(ENC(result))
    else:
        assert p.read_bytes() == ENC(result), 'readonly byte-exact preflight replay'
    print(json.dumps(dict(passed=True, readonly=not args.write, integration_pass=False,
                          source_gap_bytes=95, fixtures=2, preflight_sha256=SHA(ENC(result)))))


if __name__ == '__main__':
    main()
