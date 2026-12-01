#!/usr/bin/env python3
"""Compose the full 76,800-byte v4.1.60 image using the SYMBOLIZED 0x14056 span.

scripts/build-v4160-zero-opaque.py builds the image from the 85 .inc fragments.
This variant proves that span14056_sym.S (the symbolized, insert-tolerant,
link-time-relocated span) is a **byte-exact drop-in** for that region:

    image = [source span 0x8000..0x14056]
          + [span14056_sym.S assembled+linked at 0x14056]   <- symbolized source
          + [source span 0x14C8A..0x1AC00]

and verifies image == real decoded BIN (sha256 0ee64183…). If this passes, the
symbolized span is production-equivalent: it reproduces the firmware byte-for-byte
yet (unlike the frozen literals / pinned-addend fragments) supports instruction
insertion with auto-adjusting addresses (see verify-sym.sh).

Usage: python build-full-image-symbolized.py --tool-dir <llvm-bin> --bin <decoded.bin> --out <new-dir>
Offline static only; no hardware, no execution; output is NOT flashable.
"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EXPECTED = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SPAN_SHA = '7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983'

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

def tool(name):
    d = a.tool_dir
    return str(d / (name + '.exe' if (d / (name + '.exe')).is_file() else name))

# 1) regenerate + assemble the symbolized span -> exactly the 0x14056..0x14C8A bytes
subprocess.run([sys.executable, '-B', str(HERE / 'symbolize_span.py')], check=True)
sobj = out / 's.o'; self = out / 's.elf'; sbin = out / 'span_sym.bin'
subprocess.run([tool('clang'), '-target', 'riscv32-unknown-elf', '-march=rv32imac',
                '-mno-relax', '-c', str(HERE / 'span14056_sym.S'), '-o', str(sobj)], check=True)
subprocess.run([tool('ld.lld'), '@' + str(HERE / 'externals.defsym'),
                '--section-start=.text=0x14056', '-o', str(self), str(sobj)], check=True)
subprocess.run([tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text',
                str(self), str(sbin)], check=True)
span = sbin.read_bytes()
if len(span) != 0x14c8a - 0x14056 or hashlib.sha256(span).hexdigest() != SPAN_SHA:
    raise SystemExit('Symbolized span is not byte-identical (len=%d sha=%s)'
                     % (len(span), hashlib.sha256(span).hexdigest()))

# 2) the two source spans around the hole (sealed source build)
spans_dir = out / 'selected'
p = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/build-source-spans.py'),
                    '--tool-dir', str(a.tool_dir), '--out', str(spans_dir)],
                   capture_output=True, text=True)
if p.returncode:
    raise SystemExit('Selected source build failed: ' + p.stderr[:1000])
manifest = json.loads((spans_dir / 'NOT-FLASHABLE-spans.json').read_text(encoding='utf-8'))

# 3) compose + verify for both source-language modes
results = []
for mode in ('c', 'cpp'):
    item = next(x for x in manifest['outputs'] if x['mode'] == mode)
    data = (spans_dir / item['file']).read_bytes()
    spans = item['spans']
    if [(x['start'], x['end']) for x in spans] != [(0x8000, 0x14056), (0x14c8a, 0x1ac00)]:
        raise SystemExit('Unexpected source spans')
    s0 = data[spans[0]['file_offset']:spans[0]['file_offset'] + spans[0]['length']]
    s1 = data[spans[1]['file_offset']:spans[1]['file_offset'] + spans[1]['length']]
    image = s0 + span + s1
    digest = hashlib.sha256(image).hexdigest()
    if not (len(image) == 76800 and digest == EXPECTED and image == orig):
        raise SystemExit('mode %s: image mismatch (len=%d sha=%s)' % (mode, len(image), digest))
    (out / ('FULL-IMAGE-symbolized-span-%s.bin' % mode)).write_bytes(image)
    results.append({'mode': mode, 'bytes': len(image), 'sha256': digest,
                    'equals_original_bin': True})

report = {'passed': True, 'span_0x14056_source': 'span14056_sym.S (symbolized)',
          'span_sha256': SPAN_SHA, 'verified_against': 'ID-2966-V4.1.60-decoded.bin',
          'outputs': results, 'drop_in_equivalent': True,
          'hardware_validated': False, 'flashable_proved': False}
(out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report))
