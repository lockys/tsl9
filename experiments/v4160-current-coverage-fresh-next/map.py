#!/usr/bin/env python3
"""Read-only replay of selected prelink ownership; emit JSON to stdout."""
import argparse, collections, hashlib, json, re, runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = None
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
MAP = ROOT / 'src/compact-layout.json'

def digest(data): return hashlib.sha256(data).hexdigest()
def require(condition, message):
    if not condition: raise ValueError(message)

def assess(mapping, manifest, elf_class, root=ROOT, build=BUILD, reference=REFERENCE):
    require(digest(reference.read_bytes()) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'reference hash')
    require(reference.stat().st_size == 76800, 'reference length')
    units = manifest['native_units'] + manifest['native_data_units'] + [manifest['window'], manifest['opaque']]
    owners = collections.defaultdict(list)
    for unit in units:
        if unit['name'] == 'transport-frame': continue
        obj = elf_class(build / 'c' / unit['name'] / 'unit.o')
        for s in obj.sections:
            if s['flags'] & 2 and s['size'] and s['type'] == 1:
                owners[s['name']].append((unit['curated_unit'], obj.data(s)))
    tx = elf_class(build / 'NOT-FLASHABLE-tx-composite-c.o')
    s = tx.byname['.text.tsl9_tx_composite']
    owners[s['name']].append(('TX composite (postpass)', tx.data(s)))
    agg = elf_class(build / 'NOT-FLASHABLE-candidate-aliases-c.o')
    selected = []
    for s in agg.sections:
        if not s['flags'] & 2 or not s['size'] or s['type'] == 8 or s['name'] in mapping['exclude_sections']: continue
        match = re.search(r'_([0-9a-f]+)$', s['name'])
        if s['name'] in mapping['exceptions']: start = mapping['exceptions'][s['name']]
        elif match: start = int(match[1], 16)
        else: continue
        end = start + s['size']
        if not 0x8000 <= start < end <= 0x1ac00: continue
        require(s['type'] == 1, 'non-PROGBITS selected')
        require(not any(start < hi and lo < end for lo, hi in ((0x14056,0x14c8a),(0x1a69c,0x1a6a0))), 'selected exclusion')
        choices = owners[s['name']]
        require(len(choices) == 1, 'ambiguous owner: '+s['name'])
        source, data = choices[0]
        require(data == agg.data(s), 'object mismatch: '+s['name'])
        selected.append((start, end, s['name'], source, data))
    selected.sort()
    require(len(selected) == mapping['expected_sections'], 'section count')
    require(len({x[2] for x in selected}) == len(selected), 'duplicate sections')
    require(all(a[1] <= b[0] for a,b in zip(selected,selected[1:])), 'overlap')
    require(sum(b-a for a,b,_,_,_ in selected) == mapping['expected_bytes'], 'size')
    actual_prelink = digest(b''.join(x[4] for x in selected))
    require(actual_prelink == mapping['selected_prelink_sha256'], 'prelink digest: ' + actual_prelink)
    linked = elf_class(build.parent / 'NOT-FLASHABLE-compact-source-layout-c.elf')
    linked_sections = sorted((s for s in linked.sections if s['flags'] & 2 and s['size']), key=lambda s: s['address'])
    require(len(linked_sections) == len(selected), 'linked section count')
    reference_bytes = reference.read_bytes()
    linked_bytes = bytearray()
    differences = []
    for i, ((a,b,name,source,data), s) in enumerate(zip(selected,linked_sections)):
        require(s['name'] == '.output_'+str(i) and s['address'] == a and s['size'] == b-a and s['type'] == 1, 'linked placement')
        content = linked.data(s)
        linked_bytes.extend(content)
        differences.extend(a+j for j,(x,y) in enumerate(zip(content,reference_bytes[a-0x8000:b-0x8000])) if x != y)
    require(digest(linked_bytes) == mapping['selected_linked_sha256'], 'linked digest')
    spans=[]; gaps=[]; cursor=0x8000
    for a,b,_,_,_ in selected:
        if a > cursor: gaps.append([cursor,a])
        if spans and spans[-1][1] == a: spans[-1][1] = b
        else: spans.append([a,b])
        cursor=b
    if cursor < 0x1ac00: gaps.append([cursor,0x1ac00])
    totals=collections.Counter()
    records=[]
    for a,b,name,source,data in selected:
        classification = 'opaque-byte-carrier' if source == manifest['opaque']['curated_unit'] else 'unclassified-source-or-composite'
        totals[classification] += b-a
        records.append({'start':hex(a),'end_exclusive':hex(b),'bytes':b-a,'section':name,'owner':source,'classification':classification,'prelink_sha256':digest(data)})
    return {'scope':'selected prelink ownership; not linked reference equality', 'mapping_sha256':digest(MAP.read_bytes()), 'manifest_sha256':digest((root/'src/source-build-manifest.json').read_bytes()), 'aggregate_sha256':digest((build/'NOT-FLASHABLE-candidate-aliases-c.o').read_bytes()), 'reference_sha256':digest(reference.read_bytes()), 'prelink_sha256':actual_prelink, 'current_mapping_prelink_sha256':mapping['selected_prelink_sha256'], 'matches_current_prelink_pin':actual_prelink == mapping['selected_prelink_sha256'], 'linked_sha256':digest(linked_bytes), 'current_mapping_linked_sha256':mapping['selected_linked_sha256'], 'matches_current_linked_pin':digest(linked_bytes) == mapping['selected_linked_sha256'], 'reference_difference_addresses':[hex(x) for x in differences], 'sections':len(selected),'bytes':sum(totals.values()), 'classification_bytes':dict(totals),'spans':[[hex(a),hex(b)] for a,b in spans], 'gaps':[[hex(a),hex(b),b-a] for a,b in gaps], 'records':records}

def main():
    require(digest(MAP.read_bytes()) == 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b', 'mapping pin')
    support=runpy.run_path(str(ROOT/'scripts/source-build-support.py'))
    manifest=support['metadata']()
    elf=runpy.run_path(str(support['PARSER']))['ELF']
    p = argparse.ArgumentParser()
    p.add_argument('--build', type=Path, required=True, help='fresh selected/build/source directory')
    args = p.parse_args()
    print(json.dumps(assess(json.loads(MAP.read_text(encoding='utf-8')),manifest,elf,build=args.build),indent=2))
if __name__ == '__main__': main()
