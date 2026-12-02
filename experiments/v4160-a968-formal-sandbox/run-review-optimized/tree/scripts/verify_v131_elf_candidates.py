#!/usr/bin/env python3
"""Verify four pinned BIN-in-ELF mappings against the pinned sparse reference."""
import hashlib
import json
import struct
from pathlib import Path

import search_unmapped_elf as search
import sparse_resident_evidence as sparse

ROOT = Path(__file__).resolve().parents[1]
ELF = 'candidate-bin/ch32v208-2026-10-20/tsl9-ch32v208-candidate.elf'
ELF_SHA = '43466ef03bd09c9613ff4840684c502b11adc6d5cc9acbe8c8cd7e2d89567fc7'
CANDIDATES = (
    ('analysis/v4160-adc-config-2026-10-22/implementation/original-1892e-18986.bin', '2f5e265070408a8fcbb4172fb5a1a4574baecd33ffc971eaafb5fc02d678653e', 71298),
    ('analysis/v4160-callback-frontiers-2026-10-22/implementation/original-1979a-197b8.bin', 'e9e2a0f4b50184fa5c7b37ee004867f393b8c960fe9e66e81dc40af897114f62', 74990),
    ('analysis/v4160-nv-write-2026-10-22/implementation/original-timer-19764.bin', '0bcb7577e755f1ca9736b0fd0b05e4d3f0a0e1e0cd3a59976b947191d3df74a4', 74936),
    ('analysis/v4160-nv-write-2026-10-22/implementation/original-write-197be.bin', '3151a48b2f1025b196bfaf5de65799da21b9f699d3049d88879e4c4d3a5a8426', 75026),
)


def pinned(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('SHA-256 mismatch')
    return data


def mapping(elf, binary, expected_sha, expected_offset):
    pinned(elf, ELF_SHA)
    pinned(binary, expected_sha)
    segments = search.loads(elf)
    hits = search.matches(binary, elf)
    if len(hits) != 1 or hits[0]['file_offset'] != expected_offset:
        raise ValueError('mapping changed or ambiguous')
    hit = hits[0]
    covering = [(pos, va, pa, size) for pos, va, pa, size in segments
                if pos <= expected_offset and expected_offset + len(binary) <= pos + size]
    if len(covering) != 1:
        raise ValueError('segment ambiguous')
    pos, va, pa, size = covering[0]
    return {'file_offset': expected_offset, 'segment_file_offset': pos,
            'segment_filesz': size, 'segment_vaddr': va, 'segment_paddr': pa,
            'delta': expected_offset - pos, 'vaddr': hit['virtual_address'],
            'paddr': hit['physical_address'], 'size': len(binary)}


def compare(binary, start, segments):
    end = start + len(binary)
    overlap = mismatch = 0
    for s, data in segments:
        lo, hi = max(start, s), min(end, s + len(data))
        if lo < hi:
            overlap += hi - lo
            mismatch += sum(a != b for a, b in zip(binary[lo-start:hi-start], data[lo-s:hi-s]))
    gap_start, gap_end = 0x6eb2c, 0x6eb30
    return {'overlap_bytes': overlap, 'mismatch_bytes': mismatch,
            'uncovered_by_reference_bytes': len(binary) - overlap,
            'startup_gap_covered_bytes': max(0, min(end, gap_end) - max(start, gap_start))}


def verify(root=ROOT):
    ref = root / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023'
    descriptors = sparse.validate(root, ref)
    segments = []
    for s in descriptors:
        data = pinned((ref / s['path']).read_bytes(), s['sha256'])
        segments.append((s['start'], data))
    manifest_path = 'candidate-bin/ch32v208-2026-10-20/manifest.json'
    manifest_sha = '077d8aa4dd4e356c5ead532e387203c07d95df8d847288d13439dd4bf3495b02'
    manifest = json.loads(pinned((root / manifest_path).read_bytes(), manifest_sha))
    if manifest['outputs']['tsl9-ch32v208-candidate.elf']['sha256'] != ELF_SHA:
        raise ValueError('manifest ELF identity mismatch')
    elf = pinned((root / ELF).read_bytes(), ELF_SHA)
    loads = search.loads(elf)
    entry = struct.unpack_from('<I', elf, 24)[0]
    rows = []
    for path, sha, offset in CANDIDATES:
        binary = (root / path).read_bytes()
        m = mapping(elf, binary, sha, offset)
        rows.append({'bin': path, 'bin_sha256': sha, 'mapping': m,
                     'comparison_at_paddr': compare(binary, m['paddr'], segments)})
    return {'elf': ELF, 'elf_sha256': ELF_SHA, 'manifest': manifest_path,
            'manifest_sha256': manifest_sha, 'entry': entry,
            'pt_load_count': len(loads), 'rows': rows,
            'scope': 'file-backed PT_LOAD physical link coordinates, not observed device addresses; no hardware'}


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
