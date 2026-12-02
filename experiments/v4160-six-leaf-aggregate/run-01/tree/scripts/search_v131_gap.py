#!/usr/bin/env python3
"""Bounded offline comparison; no reconstructed image or missing byte values."""
import hashlib
import json
import runpy
import stat
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARSER = 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/intel_hex.py'
PARSER_SHA = '727ec4a519e751f72180381ab9129d58e351affd0bc467a99889f1f14e77e5df'
REFERENCE = ('analysis/v131-startup-source/wchble_rom.hex', '11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5')
FILES = [
    ('analysis/wch-resident-candidate-2026-10-21/original-dec2023/wchble_rom.hex', REFERENCE[1], 'hex'),
    ('analysis/wch-resident-candidate-2026-10-21/original/wchble_rom.hex', '5a4331c80f71dda3fc28e13481e185bda6877d8be7977cbfa0238c2f0baadf23', 'hex'),
    ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2580-V1.0.00-decoded.bin', '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb', 'boot-base-zero'),
]
# Inherit only the existing pinned BOOT comparison's base-zero coordinate;
# byte identity does not authenticate an installed device or pairing.
BOOT_INHERIT = 'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin'
BOOT_SOURCE, BOOT_SHA, _ = FILES[2]
CANDIDATE_MANIFEST = 'candidate-bin/ch32v208-2026-10-20/manifest.json'
CANDIDATE_MANIFEST_SHA = '077d8aa4dd4e356c5ead532e387203c07d95df8d847288d13439dd4bf3495b02'
CANDIDATE_BIN = 'candidate-bin/ch32v208-2026-10-20/tsl9-ch32v208-candidate.bin'
CANDIDATE_SHA = '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
GAP = set(range(0x6eb2c, 0x6eb30))
MAX_SIZE = 2 * 1024 * 1024
# Explicitly selected, sealed source maps; no recursive manifest discovery.
MAPS = [
    ('analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/source-map.json', '96ff0490ccd196ee97655a80ed44ea2b1ceee53b84ca3bad8f8f74525031c0ba'),
    ('analysis/wch-resident-candidate-2026-10-21/carrier/source-map.json', '584772679026fe79fa24dc90bfc39544d844256507450fe4ed04a8655331e503'),
]


def explicit_mappings(root):
    mappings = {}
    for path, digest in MAPS:
        file = root / path
        if not file.exists():
            continue
        if file.is_symlink() or any(p.is_symlink() for p in list(file.parents) if p != root and root in p.parents):
            raise ValueError('symlinked map: ' + path)
        with file.open('rb') as f:
            raw = f.read(8 * 1024 * 1024 + 1)
        if len(raw) > 8 * 1024 * 1024 or hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError('map size/hash mismatch: ' + path)
        doc = json.loads(raw)
        if doc['schema'] != 'WCH-reference-candidate-carrier-v1' or doc['passed'] is not True:
            raise ValueError('unexpected map schema: ' + path)
        for s in doc['segments']:
            name, start, end, size, sha = (s[k] for k in ('path', 'start', 'end_exclusive', 'bytes', 'sha256'))
            if (not isinstance(name, str) or Path(name).name != name or not name.lower().endswith('.bin')
                    or type(start) is not int or type(end) is not int or type(size) is not int
                    or not 0 <= start < end <= 0x100000000 or end - start != size or size > MAX_SIZE
                    or not isinstance(sha, str) or len(sha) != 64):
                raise ValueError('invalid segment in ' + path)
            target = (Path(path).parent / name).as_posix()
            if target in mappings:
                raise ValueError('duplicate mapping: ' + target)
            mappings[target] = (start, size, sha, path)
    # This manifest describes a conditional build artifact, not installed ROM.
    manifest = root / CANDIDATE_MANIFEST
    if manifest.exists():
        if any(p.is_symlink() for p in [manifest, *manifest.parents] if p != root and root in p.parents):
            raise ValueError('symlinked candidate manifest')
        with manifest.open('rb') as f:
            raw = f.read(8 * 1024 * 1024 + 1)
        if len(raw) > 8 * 1024 * 1024 or hashlib.sha256(raw).hexdigest() != CANDIDATE_MANIFEST_SHA:
            raise ValueError('candidate manifest size/hash mismatch')
        doc = json.loads(raw)
        output = doc['outputs']['tsl9-ch32v208-candidate.bin']
        if (doc['schema'] != 'CH32V208-conditional-candidate-delivery-v1' or doc['passed'] is not True
                or type(doc['flash_base']) is not int or doc['flash_base'] != 0x8000
                or type(doc['end_exclusive']) is not int or doc['end_exclusive'] != 0x1ac00
                or type(doc['bytes']) is not int or doc['bytes'] != 76800
                or type(output['bytes']) is not int or output['bytes'] != 76800
                or output['sha256'] != CANDIDATE_SHA):
            raise ValueError('unexpected candidate manifest')
        if CANDIDATE_BIN in mappings:
            raise ValueError('duplicate candidate mapping')
        mappings[CANDIDATE_BIN] = (0x8000, 76800, CANDIDATE_SHA, CANDIDATE_MANIFEST)
    if BOOT_INHERIT in mappings:
        raise ValueError('duplicate mapping: ' + BOOT_INHERIT)
    mappings[BOOT_INHERIT] = (0, 12288, BOOT_SHA, BOOT_SOURCE)
    return mappings


def identity_mappings(mappings):
    """Index fixed identities; conflicting coordinate scopes cannot be inherited."""
    identities = {}
    for path, (start, size, sha, source) in sorted(mappings.items()):
        identities.setdefault((size, sha), []).append((start, path, source))
    return {key: values for key, values in identities.items()
            if len({value[0] for value in values}) == 1}


def pinned(root, path, sha):
    raw = (root / path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('hash mismatch: ' + path)
    return raw


def intervals(addresses):
    out = []
    for a in sorted(addresses):
        if out and out[-1][1] == a:
            out[-1][1] += 1
        else:
            out.append([a, a + 1])
    return [[hex(a), hex(b)] for a, b in out]


def compare(ref, candidate):
    overlap = ref.keys() & candidate.keys()
    mismatches = {a for a in overlap if ref[a] != candidate[a]}
    gap_covered = GAP & candidate.keys()
    return {'overlap_bytes': len(overlap), 'mismatch_bytes': len(mismatches),
            'mismatch_ranges': intervals(mismatches), 'gap_covered': intervals(gap_covered),
            'gap_missing': intervals(GAP - candidate.keys()),
            'exact_overlap_and_gap': bool(overlap) and not mismatches and gap_covered == GAP}


def scan(root=ROOT):
    pinned(root, PARSER, PARSER_SHA)
    parse = runpy.run_path(str(root / PARSER))['parse']
    def memory(raw):
        return {a + i: b for a, data in parse(raw)['segments'] for i, b in enumerate(data)}
    ref = memory(pinned(root, *REFERENCE))
    if GAP & ref.keys():
        raise ValueError('reference gap is not absent')
    result = []
    for path, sha, kind in FILES:
        raw = pinned(root, path, sha)
        candidate = memory(raw) if kind == 'hex' else dict(enumerate(raw))
        result.append({'path': path, 'sha256': sha, 'format': kind, **compare(ref, candidate)})
    return result


def discover(root=ROOT):
    """Inspect Git-listed files only; inherit BIN coordinates solely by fixed identity."""
    pinned(root, PARSER, PARSER_SHA)
    parse = runpy.run_path(str(root / PARSER))['parse']
    def memory(raw):
        return {a + i: b for a, data in parse(raw)['segments'] for i, b in enumerate(data)}
    ref = memory(pinned(root, *REFERENCE))
    if GAP & ref.keys():
        raise ValueError('reference gap is not absent')
    listing = subprocess.check_output(
        ['git', '-C', str(root), 'ls-files', '-z', '--cached', '--others', '--exclude-standard'])
    mappings = explicit_mappings(root)
    identities = identity_mappings(mappings)
    results = []
    for name in sorted(set(listing.split(b'\0')) - {b''}):
        import os
        path = os.fsdecode(name)
        if Path(path).suffix.lower() not in ('.hex', '.bin'):
            continue
        entry = {'path': path}
        try:
            file = root / path
            # Do not traverse symlinked directories or inspect non-regular files.
            parts = Path(path).parts
            if any((root.joinpath(*parts[:i])).is_symlink() for i in range(1, len(parts))):
                entry['classification'] = 'skipped_non_regular'
            else:
                info = file.lstat()
                if not stat.S_ISREG(info.st_mode):
                    entry['classification'] = 'skipped_non_regular'
                elif info.st_size > MAX_SIZE:
                    entry.update(classification='skipped_oversize', size=info.st_size)
                else:
                    with file.open('rb') as f:
                        raw = f.read(MAX_SIZE + 1)
                    if len(raw) > MAX_SIZE:
                        entry['classification'] = 'skipped_oversize'
                    else:
                        entry.update(size=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                        comparison = None
                        if file.suffix.lower() == '.bin':
                            mapping = mappings.get(Path(path).as_posix())
                            if path == BOOT_INHERIT:
                                entry['mapping_method'] = 'inherit'
                            if mapping is None:
                                matches = identities.get((len(raw), entry['sha256']), [])
                                if matches:
                                    start, matched_path, source = matches[0]
                                    mapping = (start, len(raw), entry['sha256'], source)
                                    entry.update(mapping_method='identity_inherit',
                                                 identity_source=matched_path)
                                else:
                                    entry['classification'] = 'unmapped_bin'
                            if mapping is not None and (len(raw), entry['sha256']) != mapping[1:3]:
                                entry['classification'] = 'mapping_identity_mismatch'
                                entry['mapping_source'] = mapping[3]
                            elif mapping is not None:
                                entry['mapping_source'] = mapping[3]
                                entry['mapping_start'] = hex(mapping[0])
                                comparison = compare(ref, {mapping[0] + i: b for i, b in enumerate(raw)})
                        elif not raw.startswith(b':'):
                            entry['classification'] = 'noncanonical_or_non_intel_hex'
                        else:
                            try:
                                comparison = compare(ref, memory(raw))
                            except (ValueError, KeyError, IndexError, UnicodeError) as exc:
                                entry.update(classification='hex_rejected_by_strict_parser', reason=str(exc))
                        if comparison is not None:
                            entry.update(comparison)
                            if comparison['exact_overlap_and_gap']:
                                entry['classification'] = 'matching_overlap_full_gap_candidate'
                            elif comparison['mismatch_bytes']:
                                entry['classification'] = 'conflicting_overlap'
                            elif comparison['overlap_bytes']:
                                entry['classification'] = 'matching_overlap_incomplete_gap'
                            else:
                                entry['classification'] = 'no_overlap'
        except OSError:
            entry['classification'] = 'unreadable'
        results.append(entry)
    return results


if __name__ == '__main__':
    print(json.dumps({'pinned': scan(), 'discovered': discover()}, indent=2))
