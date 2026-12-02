#!/usr/bin/env python3
"""Build a MODIFIED v4.1.60 image from source: splice the (optionally feature-patched)
0x14056 dispatcher span between the two anchored source spans, letting span2 shift.

image = [source span1  0x8000..0x14056]           (anchored at 0x8000)
      + [span14056 asm, 0x14056..0x14056+L]        (span14056_sym.S, optionally patched)
      + [source span2  0x14c8a+delta..0x1ac00+delta] (anchored at 0x14c8a+delta)
  where delta = L - 3124.

With no feature (delta=0) it must reproduce the real BIN byte-for-byte (sha256 0ee64183…):
the regression anchor proving the pipeline is faithful. With a feature, span14056 grows,
span2 shifts by delta, and every cross-reference auto-recomputes:
  * span14056 externals and the 3 span2-range witnesses get += delta;
  * the aggregate's span1 refs into span2 and span2-internal refs re-resolve via the
    anchored link (--no-relax, symbolic).

Offline static only; output is NOT flashable and NOT hardware-validated.
Usage: python build-modified-image.py <llvm-bin-dir> <decoded.bin> [--feature readonly-diag]
"""
import hashlib, json, re, runpy, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TOOL = Path(sys.argv[1]); BIN = Path(sys.argv[2])
FEATURE = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] == '--feature' else None
FEATURE = sys.argv[4] if FEATURE and len(sys.argv) > 4 else None
def tool(n): return str(TOOL / (n + '.exe' if (TOOL / (n + '.exe')).is_file() else n))
ELF = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
mapping = json.loads((ROOT / 'src/compact-layout.json').read_text(encoding='utf-8'))
SPANDIR = ROOT / 'experiments/v4160-14056-span-asm-byte-identical'
EXPECTED = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WIT = {'tsl9_boot_resident_40000': 0x40000, 'tsl9_incoming_external_14056': 0x14056,
       'tsl9_input_state_decoders_static_data_1ab48': 0x1ab48,
       'tsl9_record_field_transitions_static_data_1a078': 0x1a078,
       'tsl9_registered_callbacks_static_data_1a638': 0x1a638,
       '__tsl9v4160_data_2000b18c': 0x2000b18c}
LO1, HI1, LO2, HI2 = 0x8000, 0x14056, 0x14c8a, 0x1ac00
out = Path(tempfile.mkdtemp())
orig = BIN.read_bytes()
assert hashlib.sha256(orig).hexdigest() == EXPECTED, 'reference BIN mismatch'

# --- 1) feature-patch span14056_sym.S (or use as-is), return asm text + delta ------------
subprocess.run([sys.executable, '-B', str(SPANDIR / 'symbolize_span.py')], check=True)
asm = (SPANDIR / 'span14056_sym.S').read_text(encoding='utf-8')
NEWCMD = 0xac
if FEATURE == 'readonly-diag':
    # (a) prepend a command compare at the top of the classifier (after regs saved at a_1406a):
    #     if cmd(a1)==0xAC -> a_newdiag. Existing routing is untouched (falls through on miss).
    asm = asm.replace('a_1406c: beq\ta1, a5, a_1408e',
        '\t.option norvc\n'
        '\taddi\ta5, zero, 0x%x\n' % NEWCMD +
        '\tbeq\ta1, a5, a_newdiag\n'
        '\taddi\ta5, zero, 0x55\n'            # restore a5 = 0x55 (clobbered) as the original had
        'a_1406c: beq\ta1, a5, a_1408e', 1)
    # (b) append the read-only handler just before the end label a_14c86 / span end.
    #     returns a fixed marker in a0 and exits via the shared epilogue a_14098.
    asm = asm.rstrip() + ('\n\t.option norvc\n'
        'a_newdiag:\n'
        '\taddi\ta0, zero, 0x%x\n' % NEWCMD +   # a0 = 0xAC diagnostic marker (read-only, no mem/call)
        '\t.option rvc\n\tc.j\ta_14098\n')
patched = out / 'span_mod.S'; patched.write_text(asm, encoding='utf-8')
# assemble at 0x14056; defsym span14056 externals (span2-range get += delta AFTER we know delta)
# First assemble with delta=0 externals to measure L; then if delta!=0 re-link with adjusted defsym.
defsym = [l for l in (SPANDIR / 'externals.defsym').read_text(encoding='utf-8').splitlines() if l.strip()]
def assemble_span(delta):
    obj = out / 'span.o'; el = out / 'span.elf'; bn = out / 'span.bin'
    subprocess.run([tool('clang'), '-target', 'riscv32-unknown-elf', '-march=rv32imac', '-mno-relax',
                    '-c', str(patched), '-o', str(obj)], check=True)
    ds = []
    for l in defsym:
        m = re.match(r'--defsym=(\w+)=0x([0-9a-f]+)', l)
        v = int(m.group(2), 16); v += delta if LO2 <= v < HI2 else 0
        ds.append('--defsym=%s=0x%x' % (m.group(1), v))
    subprocess.run([tool('ld.lld'), *ds, '--section-start=.text=0x14056', '-o', str(el), str(obj)],
                   check=True, capture_output=True)
    subprocess.run([tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text', str(el), str(bn)], check=True)
    return bn.read_bytes()
span = assemble_span(0)
delta = len(span) - (HI2 - LO1 - (HI1 - LO1)) if False else len(span) - 0x0c34  # 0x14c8a-0x14056
delta = len(span) - (0x14c8a - 0x14056)
if delta != 0:
    span = assemble_span(delta)  # re-link with span2-range externals shifted
print('span14056 len=%d delta=%d feature=%s' % (len(span), delta, FEATURE))

# --- 2) anchored aggregate: span1 @0x8000, span2 @0x14c8a+delta --------------------------
sp = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/build-source-spans.py'),
                     '--tool-dir', str(TOOL), '--out', str(out / 'spans')], capture_output=True, text=True)
if sp.returncode:
    raise SystemExit('source-spans build failed: ' + sp.stderr[:800])
agg = out / 'spans' / 'build' / 'source' / 'NOT-FLASHABLE-candidate-aliases-c.o'
elf = ELF(agg)
sel = []
for s in elf.sections:
    if not (s['flags'] & 2 and s['size']) or s['type'] == 8 or s['name'] in mapping['exclude_sections']:
        continue
    m = re.search(r'_([0-9a-f]+)$', s['name'])
    start = mapping['exceptions'].get(s['name'], int(m[1], 16) if m else None)
    if start is None or not (LO1 <= start < start + s['size'] <= HI2):
        continue
    sel.append((start, s['name']))
sel.sort()
run1 = [n for a, n in sel if a < HI1]; run2 = [n for a, n in sel if a >= LO2]
ld = out / 'agg.ld'
ld.write_text('OUTPUT_ARCH(riscv)\nPHDRS { e PT_NULL FLAGS(0); }\nSECTIONS {\n'
              ' . = 0x%x;\n .s0 : SUBALIGN(1) { %s } :NONE\n'
              ' . = 0x%x;\n .s1 : SUBALIGN(1) { %s } :NONE\n'
              ' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*)'
              ' *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }\n}\n'
              % (LO1, ' '.join('KEEP(*(%s))' % n for n in run1),
                 LO2 + delta, ' '.join('KEEP(*(%s))' % n for n in run2)), encoding='utf-8')
wit = ['--defsym=%s=0x%x' % (k, v + (delta if LO2 <= v < HI2 else 0)) for k, v in WIT.items()]
dest = out / 'agg.elf'
subprocess.run([tool('ld.lld'), '--no-undefined', '--no-relax', '-T', str(ld), str(agg), *wit, '-o', str(dest)],
               check=True, capture_output=True)
r = ELF(dest)
def section_bytes(name): return next(r.data(s) for s in r.sections if s['name'] == name)
span1, span2 = section_bytes('.s0'), section_bytes('.s1')
assert len(span1) == HI1 - LO1 and len(span2) == HI2 - LO2, (len(span1), len(span2))

# --- 3) compose + verify ----------------------------------------------------------------
image = span1 + span + span2
digest = hashlib.sha256(image).hexdigest()
(out / 'image.bin').write_bytes(image)
print('image bytes=%d sha256=%s' % (len(image), digest))
print('entry first byte = 0x%02x (must be 0x6F)' % image[0])
if FEATURE is None:
    ok = (len(image) == 76800 and digest == EXPECTED and image == orig)
    print('REGRESSION %s: unmodified anchored-combine == 0ee64183' % ('PASS' if ok else 'FAIL'))
    sys.exit(0 if ok else 1)
else:
    base_ok = (span1[:0x62] == orig[:0x62])  # span1 head (pre any ref change) sanity
    print('FEATURE build: bytes=%d (orig+%d), entry0=0x%02x, feature-cmd=0x%x' % (len(image), len(image) - 76800, image[0], NEWCMD))
    print('kept existing span1 head identical: %s' % base_ok)
    sys.exit(0)
