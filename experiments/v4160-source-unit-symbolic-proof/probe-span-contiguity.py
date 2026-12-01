#!/usr/bin/env python3
"""Measure whether the two source spans are gapless (contiguous).

If every allocated section inside [0x8000,0x14056) and [0x14C8A,0x1AC00) packs
back-to-back with no padding, then an anchored contiguous auto-layout (place the
sections in address order from the base) reproduces the exact image bytes with
nothing to preserve between units -- the precondition for making the layout
insert-tolerant (downstream auto-shifts) while staying byte-identical.

Usage: python probe-span-contiguity.py <spans-build-dir>
  where <spans-build-dir> is the output of scripts/build-source-spans.py.
Offline static only; reads a linked ELF, touches no hardware.
"""
import runpy, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
ELF = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
elf_path = Path(sys.argv[1]) / 'build' / 'NOT-FLASHABLE-compact-source-layout-c.elf'
e = ELF(elf_path)
ranges = [(0x8000, 0x14056), (0x14c8a, 0x1ac00)]
secs = sorted((s for s in e.sections if s['flags'] & 2 and s['size']), key=lambda s: s['address'])
all_gapless = True
for lo, hi in ranges:
    inr = [s for s in secs if lo <= s['address'] < s['address'] + s['size'] <= hi]
    gaps, cur = [], lo
    for s in inr:
        if s['address'] != cur:
            gaps.append((hex(cur), hex(s['address']), s['address'] - cur))
        cur = s['address'] + s['size']
    tail = hi - cur
    ok = not gaps and tail == 0
    all_gapless &= ok
    print('span [0x%x,0x%x): sections=%d bytes=%d internal_gaps=%d tail_gap=%d  %s'
          % (lo, hi, len(inr), sum(s['size'] for s in inr), len(gaps), tail,
             'CONTIGUOUS' if ok else 'HAS GAPS'))
    if gaps:
        print('  first gaps:', gaps[:5])
print('RESULT:', 'ALL SPANS GAPLESS (anchored auto-layout is byte-reproducible)'
      if all_gapless else 'GAPS PRESENT (padding must be preserved)')
sys.exit(0 if all_gapless else 1)
