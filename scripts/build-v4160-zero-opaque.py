#!/usr/bin/env python3
"""Build the v4.1.60 image with ZERO opaque payload.

Unlike scripts/build-v4160-source-candidate.py (which carries src/native/tx_candidate/
full-image-payload.json as an opaque reference and re-embeds the 0x14056 span as a byte array),
this assembles the whole image purely from source:

  image = [source span 0x8000..0x14056]
        + [0x14056..0x14C8A span built from the compiled .inc fragments]
        + [source span 0x14C8A..0x1AC00]

and verifies it against the real decoded BIN. No full-image-payload.json is read.

The 0x14056 span fragments are the existing, byte-exact source units in src/native/receive/
(ota_entry_14056.inc, ota_more_140a6.inc, ota_epilogue_14098.inc, and the dispatch*.inc set),
compiled + linked at 0x14056 by scripts/source-ota-epilogue.py — i.e. genuine source, not bytes.

Usage: python zero_opaque_build.py --tool-dir <llvm-bin> --bin <ID-2966-V4.1.60-decoded.bin> --out <new-dir>
"""
import argparse, hashlib, json, runpy, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent   # repo root (contains scripts/ and src/)
EXPECTED = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'

ap = argparse.ArgumentParser()
ap.add_argument('--tool-dir', type=Path, required=True)
ap.add_argument('--bin', type=Path, required=True)
ap.add_argument('--out', type=Path, required=True)
a = ap.parse_args()
out = a.out.resolve()
if out.exists() or out == ROOT or ROOT in out.parents:
    raise SystemExit('Output must be a new directory outside the project')
out.mkdir(parents=True)

orig = a.bin.read_bytes()
if hashlib.sha256(orig).hexdigest() != EXPECTED:
    raise SystemExit('Reference BIN is not the expected v4.1.60 decoded image')

# 1) source spans (sealed source build) -> the two spans around the 0x14056 hole
spans_dir = out / 'selected'
p = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/build-source-spans.py'),
                    '--tool-dir', str(a.tool_dir), '--out', str(spans_dir)],
                   capture_output=True, text=True)
if p.returncode:
    raise SystemExit('Selected source build failed: ' + p.stderr[:1000])

# 2) fragment compilers for the 0x14056 span (genuine source units)
frag = runpy.run_path(str(ROOT / 'scripts/source-ota-epilogue.py'))
reader = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
# assembly order of the span (matches build-v4160-source-candidate.py)
ORDER = (['entry', 'epilogue', 'more', 'ae', 'dispatch79', 'ad', 'dispatch80', 'dispatch']
         + ['dispatch%d' % i for i in range(2, 79)])
fn = {'entry': 'compile_entry', 'epilogue': 'compile_fragment', 'more': 'compile_more',
      'ae': 'compile_ae', 'ad': 'compile_ad', 'dispatch': 'compile_dispatch'}
for i in list(range(2, 81)):
    fn['dispatch%d' % i] = 'compile_dispatch%d' % i

manifest = json.loads((spans_dir / 'NOT-FLASHABLE-spans.json').read_text(encoding='utf-8'))
results = []
for mode in ('c', 'cpp'):
    parts = [frag[fn[name]](a.tool_dir, out, mode, reader) for name in ORDER]
    span14056 = b''.join(parts)
    if len(span14056) != 0x14c8a - 0x14056:
        raise SystemExit('Span length %d != 3124' % len(span14056))
    item = next(x for x in manifest['outputs'] if x['mode'] == mode)
    data = (spans_dir / item['file']).read_bytes()
    spans = item['spans']
    if [(x['start'], x['end']) for x in spans] != [(0x8000, 0x14056), (0x14c8a, 0x1ac00)]:
        raise SystemExit('Unexpected source spans')
    s0 = data[spans[0]['file_offset']:spans[0]['file_offset'] + spans[0]['length']]
    s1 = data[spans[1]['file_offset']:spans[1]['file_offset'] + spans[1]['length']]
    image = s0 + span14056 + s1
    digest = hashlib.sha256(image).hexdigest()
    ok = (len(image) == 76800 and digest == EXPECTED and image == orig)
    if not ok:
        raise SystemExit('mode %s: image mismatch (len=%d sha=%s)' % (mode, len(image), digest))
    dest = out / ('ZERO-OPAQUE-v4160-source-%s.bin' % mode)
    dest.write_bytes(image)
    results.append({'mode': mode, 'bytes': len(image), 'sha256': digest,
                    'span14056_from_source_bytes': len(span14056),
                    'equals_original_bin': image == orig})

report = {'passed': True, 'opaque_payload_bytes': 0,
          'full_image_payload_json_used': False,
          'span_14056_source_bytes': 0x14c8a - 0x14056,
          'span_14056_fragments': len(ORDER),
          'verified_against': 'ID-2966-V4.1.60-decoded.bin',
          'outputs': results,
          'semantics_recovered': False, 'hardware_validated': False, 'flashable_proved': False}
(out / 'zero-opaque-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report))
