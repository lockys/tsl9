"""Cross-check sparse diagnostic inputs against the pinned original Intel HEX."""
import hashlib
import json
import runpy
from pathlib import Path

HEX_SHA = '11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5'
HEX_GIT_BLOB = '13202d1678c9766117d787d98b4de55ed61fc571'
PARSER_SHA = '727ec4a519e751f72180381ab9129d58e351affd0bc467a99889f1f14e77e5df'
MAP_SHA = '96ff0490ccd196ee97655a80ed44ea2b1ceee53b84ca3bad8f8f74525031c0ba'

def validate(root, ref):
    raw = (root / 'analysis/v131-startup-source/wchble_rom.hex').read_bytes()
    blob = hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()
    if hashlib.sha256(raw).hexdigest() != HEX_SHA or blob != HEX_GIT_BLOB:
        raise ValueError('official HEX hash mismatch')
    parser = root / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/intel_hex.py'
    if hashlib.sha256(parser.read_bytes()).hexdigest() != PARSER_SHA:
        raise ValueError('HEX parser hash mismatch')
    parsed = runpy.run_path(str(parser))['parse'](raw)
    mem = {start + i: b for start, data in parsed['segments'] for i, b in enumerate(data)}
    raw_map = (ref / 'source-map.json').read_bytes()
    if hashlib.sha256(raw_map).hexdigest() != MAP_SHA:
        raise ValueError('Reference map changed')
    m = json.loads(raw_map)
    segments = m['segments']
    if not m['passed'] or len(segments) != 17:
        raise ValueError('Reference segments changed')
    covered = set()
    for s in segments:
        path = (ref / s['path']).resolve()
        start, end = s['start'], s['end_exclusive']
        if path.parent != ref or path.suffix != '.bin' or end - start != s['bytes'] or end <= start:
            raise ValueError('Invalid reference segment')
        addresses = set(range(start, end))
        if covered & addresses or not addresses <= mem.keys():
            raise ValueError('Reference overlaps or covers missing HEX bytes')
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != s['sha256'] or data != bytes(mem[p] for p in range(start, end)):
            raise ValueError('Reference segment differs from HEX')
        covered.update(addresses)
    if covered != mem.keys():
        raise ValueError('Reference coverage differs from HEX')
    if segments[0]['start'] != 0x40000 or segments[0]['end_exclusive'] != 0x6ea66 or segments[-1]['start'] != 0x6eaa4 or segments[-1]['end_exclusive'] != 0x6eb2c:
        raise ValueError('Reference extents changed')
    if [p for p in range(0x6eaa4, 0x6eb30) if p not in covered] != list(range(0x6eb2c, 0x6eb30)):
        raise ValueError('Startup source coverage changed')
    return segments
