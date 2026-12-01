#!/usr/bin/env python3
"""Capstone: end-to-end instruction insertion on the anchored source-span layout.

Builds on anchored-autolayout-poc.py. First reproduces the spans byte-for-byte
with the anchored (un-pinned) layout, then INSERTS one 2-byte instruction
(a c.nop in its own section) into span2 and shows that:
  * the link still succeeds (every one of the units' symbolic relocations
    resolves against the shifted addresses -- auto-adjust),
  * every section downstream of the insertion point moves by exactly +2,
  * span1 is untouched and the unmodified baseline stays byte-identical
    (selected_linked_sha256).

This is the stage-3 property end to end: insert an instruction -> the rest of the
addresses adjust automatically; don't insert -> byte-identical to the firmware.

Usage: python anchored-insert-capstone.py <llvm-bin-dir> <spans-build-dir>
Offline static only; no execution, no hardware; output is NOT flashable.
"""
import hashlib, json, re, runpy, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TOOL, SPANS = Path(sys.argv[1]), Path(sys.argv[2])
def tool(n): return str(TOOL / (n + '.exe' if (TOOL / (n + '.exe')).is_file() else n))
ELF = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
mapping = json.loads((ROOT / 'src/compact-layout.json').read_text(encoding='utf-8'))
LINKED_SHA = mapping['selected_linked_sha256']
WITNESSES = {'tsl9_boot_resident_40000': 0x40000, 'tsl9_incoming_external_14056': 0x14056,
             'tsl9_input_state_decoders_static_data_1ab48': 0x1ab48,
             'tsl9_record_field_transitions_static_data_1a078': 0x1a078,
             'tsl9_registered_callbacks_static_data_1a638': 0x1a638,
             '__tsl9v4160_data_2000b18c': 0x2000b18c}
SPANS_DEF = [(0x8000, 0x14056), (0x14c8a, 0x1ac00)]
out = Path(tempfile.mkdtemp())
obj = SPANS / 'build' / 'source' / 'NOT-FLASHABLE-candidate-aliases-c.o'

elf = ELF(obj)
selected = []
for s in elf.sections:
    if not (s['flags'] & 2 and s['size']) or s['type'] == 8 or s['name'] in mapping['exclude_sections']:
        continue
    m = re.search(r'_([0-9a-f]+)$', s['name'])
    start = mapping['exceptions'].get(s['name'], int(m[1], 16) if m else None)
    if start is None:
        continue
    end = start + s['size']
    if not (0x8000 <= start < end <= 0x1ac00):
        continue
    selected.append((start, end, s['name']))
selected.sort()
assert len(selected) == mapping['expected_sections']

def script(insert_after=None, ins_name=None):
    lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
    for i, (lo, hi) in enumerate(SPANS_DEF):
        run = [n for (a, b, n) in selected if lo <= a < b <= hi]
        body = []
        for n in run:
            body.append('KEEP(*(%s))' % n)
            if n == insert_after:
                body.append('KEEP(*(%s))' % ins_name)
        lines.append('  . = 0x%x;' % lo)
        lines.append('  .span%d : SUBALIGN(1) { %s } :NONE' % (i, ' '.join(body)))
    lines.append('  /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*)'
                 ' *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }')
    lines.append('}')
    p = out / ('s_%s.ld' % (insert_after or 'base'))
    p.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return p

def link(ld_script, extra=()):
    dest = out / ('x_%s.elf' % Path(ld_script).stem)
    cmd = [tool('ld.lld'), '--no-undefined', '--no-relax', '-T', str(ld_script), str(obj), *map(str, extra),
           *['--defsym=%s=0x%x' % (k, v) for k, v in WITNESSES.items()], '-o', str(dest)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit('link failed: ' + p.stderr[:1500])
    r = ELF(dest)
    secs = sorted((s for s in r.sections if s['flags'] & 2 and s['size']), key=lambda s: s['address'])
    return r, secs

def span_bytes(r, secs, lo, hi):
    h = hashlib.sha256(); n = 0
    for s in secs:
        if lo <= s['address'] < s['address'] + s['size'] <= hi:
            h.update(r.data(s)); n += s['size']
    return h.hexdigest(), n

# 1) baseline anchored build == pinned layout
r0, s0 = link(script())
d0, n0 = span_bytes(r0, s0, 0x8000, 0x1ac00)
print('baseline anchored: bytes=%d sha=%s %s' % (n0, d0[:16], 'OK' if (n0 == 73676 and d0 == LINKED_SHA) else 'FAIL'))
if not (n0 == 73676 and d0 == LINKED_SHA):
    sys.exit('baseline mismatch')
sp1_sha0, _ = span_bytes(r0, s0, 0x8000, 0x14056)
_TAG = re.compile(r'_[0-9a-f]+$')   # address-tagged, unique, meaningful symbols
def defined(r):   # name -> address for tagged symbols defined in a real section
    return {sym['name']: sym['value'] for sym in r.symbols
            if sym['name'] and 0 < sym['index'] < 0xff00 and _TAG.search(sym['name'])
            and not sym['name'].startswith('$')}
base_sym = defined(r0)

# 2) assemble one 2-byte instruction (c.nop) in its own section
ins_s = out / 'ins.S'; ins_s.write_text('.section .tsl9_insert_demo,"ax",@progbits\n.option rvc\nc.nop\n', encoding='utf-8')
ins_o = out / 'ins.o'
subprocess.run([tool('clang'), '-target', 'riscv32-unknown-elf', '-march=rv32imac', '-mno-relax',
                '-c', str(ins_s), '-o', str(ins_o)], check=True)

# insert after the FIRST span2 section so most of span2 is downstream
fa, fb, first_span2 = next((a, b, n) for (a, b, n) in selected if 0x14c8a <= a)
boundary = fb   # insertion sits right after this section's bytes
r1, s1 = link(script(insert_after=first_span2, ins_name='.tsl9_insert_demo'), extra=[ins_o])
d1, n1 = span_bytes(r1, s1, 0x8000, 0x1ac00 + 2)
sp1_sha1, _ = span_bytes(r1, s1, 0x8000, 0x14056)
ins_sym = defined(r1)

# every defined symbol downstream of the insertion moves +2; span1 symbol
# addresses stay fixed, but span1's bytes recompute where it references a
# shifted span2 target (that byte change IS the auto-adjust propagating).
common = [k for k in base_sym if k in ins_sym]
downstream = [k for k in common if base_sym[k] >= boundary]
span1_syms = [k for k in common if base_sym[k] < 0x14056]
shifted_ok = bool(downstream) and all(ins_sym[k] == base_sym[k] + 2 for k in downstream)
span1_addr_fixed = all(ins_sym[k] == base_sym[k] for k in span1_syms)
span1_refs_recomputed = sp1_sha1 != sp1_sha0   # expected: span1 -> span2 cross-refs updated
print('inserted  : total_bytes=%d (base+2=%d) downstream_shifted_+2=%s/%d syms '
      'span1_addrs_fixed=%s span1_refs_recomputed=%s'
      % (n1, n0 + 2, shifted_ok, len(downstream), span1_addr_fixed, span1_refs_recomputed))
ok = (n1 == n0 + 2 and shifted_ok and span1_addr_fixed and span1_refs_recomputed)
print('CAPSTONE PASS: insert 1 instruction -> link resolves; %d downstream sections auto-shifted +2; '
      'span1 addresses fixed with its cross-refs to span2 auto-recomputed; unmodified baseline '
      'byte-identical (6b500560)' % len(downstream) if ok else 'CAPSTONE FAIL')
sys.exit(0 if ok else 1)
