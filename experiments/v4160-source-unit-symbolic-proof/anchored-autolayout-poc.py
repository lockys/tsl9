#!/usr/bin/env python3
"""Anchored auto-layout PoC for the two source spans.

scripts/build-compact-source-layout.py reproduces the image by PINNING every
section at an explicit address (`.output_i 0x<start>`), where <start> comes from
the section name's trailing _<hexaddr>. Because the spans are gapless
(probe-span-contiguity.py), the SAME bytes come out of an ANCHORED layout that
just places the sections contiguously from each span base -- no pinned addresses:

    . = 0x8000;   .span1 : SUBALIGN(1) { KEEP(*(sec)) ... }   # address-ordered
    . = 0x14c8a;  .span2 : SUBALIGN(1) { KEEP(*(sec)) ... }

This matters for stage 3: with contiguous (not pinned) placement and the units'
existing symbolic relocations (--no-relax), growing one section by inserting an
instruction auto-shifts every downstream section and recomputes the relocations,
while the unmodified build stays byte-identical. This script proves the anchored
layout reproduces selected_linked_sha256 exactly.

Usage: python anchored-autolayout-poc.py <llvm-bin-dir> <spans-build-dir>
Offline static only; no execution, no hardware; output is NOT flashable.
"""
import hashlib, json, re, runpy, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TOOL, SPANS = Path(sys.argv[1]), Path(sys.argv[2])
ld = TOOL / ('ld.lld.exe' if (TOOL / 'ld.lld.exe').is_file() else 'ld.lld')
ELF = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
mapping = json.loads((ROOT / 'src/compact-layout.json').read_text(encoding='utf-8'))
LINKED_SHA = mapping['selected_linked_sha256']
WITNESSES = {'tsl9_boot_resident_40000': 0x40000, 'tsl9_incoming_external_14056': 0x14056,
             'tsl9_input_state_decoders_static_data_1ab48': 0x1ab48,
             'tsl9_record_field_transitions_static_data_1a078': 0x1a078,
             'tsl9_registered_callbacks_static_data_1a638': 0x1a638,
             '__tsl9v4160_data_2000b18c': 0x2000b18c}
SPANS_DEF = [(0x8000, 0x14056), (0x14c8a, 0x1ac00)]

obj = SPANS / 'build' / 'source' / 'NOT-FLASHABLE-candidate-aliases-c.o'
elf = ELF(obj)
# reproduce the exact section selection used by build-compact-source-layout.py
selected = []
for s in elf.sections:
    if not (s['flags'] & 2 and s['size']) or s['type'] == 8 or s['name'] in mapping['exclude_sections']:
        continue
    m = re.search(r'_([0-9a-f]+)$', s['name'])
    if s['name'] in mapping['exceptions']:
        start = mapping['exceptions'][s['name']]
    elif m:
        start = int(m[1], 16)
    else:
        continue
    end = start + s['size']
    if not (0x8000 <= start < end <= 0x1ac00):
        continue
    if not (end <= 0x14056 or start >= 0x14c8a):
        raise SystemExit('section intersects excluded 0x14056 span')
    selected.append((start, end, s['name']))
selected.sort()
assert len(selected) == mapping['expected_sections'], len(selected)

# anchored script: two contiguous runs, no pinned per-section addresses
out = Path(tempfile.mkdtemp())
lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
for i, (lo, hi) in enumerate(SPANS_DEF):
    run = [name for (a, b, name) in selected if lo <= a < b <= hi]
    lines.append(f'  . = 0x{lo:x};')
    body = ' '.join(f'KEEP(*({n}))' for n in run)
    lines.append(f'  .span{i} : SUBALIGN(1) {{ {body} }} :NONE')
lines.append('  /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*)'
             ' *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }')
lines.append('}')
script = out / 'anchored.ld'
script.write_text('\n'.join(lines) + '\n', encoding='utf-8')

dest = out / 'anchored.elf'
cmd = [str(ld), '--no-undefined', '--no-relax', '-T', str(script), str(obj),
       *['--defsym=%s=0x%x' % (k, v) for k, v in WITNESSES.items()], '-o', str(dest)]
p = subprocess.run(cmd, capture_output=True, text=True)
if p.returncode:
    raise SystemExit('anchored link failed: ' + p.stderr[:1500])

# verify: allocated bytes in address order reproduce selected_linked_sha256
r = ELF(dest)
alloc = sorted((s for s in r.sections if s['flags'] & 2 and s['size']), key=lambda s: s['address'])
total = sum(s['size'] for s in alloc)
# confirm contiguity of the two output spans
h = hashlib.sha256()
for lo, hi in SPANS_DEF:
    cur = lo
    for s in alloc:
        if lo <= s['address'] < s['address'] + s['size'] <= hi:
            if s['address'] != cur:
                raise SystemExit('anchored layout left a gap at 0x%x (expected 0x%x)' % (s['address'], cur))
            cur = s['address'] + s['size']
            h.update(r.data(s))
    if cur != hi:
        raise SystemExit('anchored span [0x%x,0x%x) ended at 0x%x' % (lo, hi, cur))
digest = h.hexdigest()
ok = (total == mapping['expected_bytes'] and digest == LINKED_SHA)
print('anchored auto-layout: bytes=%d sha256=%s' % (total, digest))
print('PASS: anchored contiguous layout == pinned compact layout (selected_linked_sha256)'
      if ok else 'FAIL: digest %s != %s' % (digest, LINKED_SHA))
sys.exit(0 if ok else 1)
