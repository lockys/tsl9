#!/usr/bin/env python3
"""Transform `llvm-objdump -M no-aliases` output of the 0x14056 span into byte-identical,
readable RISC-V assembly (span14056.S).

Pipeline (see verify.sh): extract the 3124 original bytes -> emit a literal `.2byte/.4byte`
scaffold labelling every instruction address as a_<addr> -> assemble+link at 0x14056 ->
`llvm-objdump -d --no-show-raw-insn -M no-aliases` -> this script.

Rules that guarantee the reassembled bytes are identical:
 - per-instruction `.option rvc`/`norvc` toggling, keyed on the original instruction length
   (2 => rvc + explicit c.* mnemonic, 4 => norvc + base mnemonic), so the assembler cannot
   auto-compress a base form nor reject an explicit compressed form;
 - intra-span branch/jump targets become local labels a_<addr> (section-relative, resolved at
   assemble time);
 - external-target jumps (target outside 0x14056..0x14C8A) are emitted as the original literal
   `.2byte/.4byte` encoding with the decoded mnemonic in a comment, because a compressed jump's
   cross-section displacement is not known at assemble time and would otherwise be widened.

Usage: python generate_span_asm.py <linear.asm> <span.objdump> <out.S>
"""
import re, sys
LINEAR, OBJD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
LO, HI = 0x14056, 0x14c8a
JUMP = {'beq','bne','blt','bge','bltu','bgeu','beqz','bnez','jal','j','c.beqz','c.bnez','c.j','c.jal'}
hexof = {}
for l in open(LINEAR):
    m = re.match(r'\s*0x([0-9a-f]{8})\s+([0-9a-f]+)\s', l)
    if m:
        a = int(m.group(1), 16)
        if LO <= a < HI:
            hexof[a] = m.group(2)
out = ['\t.text', '\t.option norelax', '\t.globl span_14056', 'span_14056:']
prev = [None]
def setopt(want):
    if want != prev[0]:
        out.append('\t.option ' + ('rvc' if want else 'norvc')); prev[0] = want
for l in open(OBJD):
    m = re.match(r'\s*([0-9a-f]+):\s+(.*)$', l)
    if not m:
        continue
    addr = int(m.group(1), 16); a = m.group(2).strip()
    if not a or addr not in hexof:
        continue
    raw = bytes.fromhex(hexof[addr]); n = len(raw); le = int.from_bytes(raw, 'little')
    parts = a.split(None, 1); op = parts[0]; rest = parts[1] if len(parts) > 1 else ''
    lbl = 'a_%05x: ' % addr
    tv = None
    if op in JUMP and rest:
        mt = re.search(r'0x([0-9a-f]+)(?: <[^>]*>)?\s*$', rest)
        if mt:
            tv = int(mt.group(1), 16)
    if op in JUMP and tv is not None and not (LO <= tv < HI):
        d = ('.2byte 0x%04x' % le) if n == 2 else ('.4byte 0x%08x' % le)
        out.append(lbl + '%s\t/* %s */' % (d, a)); continue
    if op in JUMP and tv is not None:
        rest = re.sub(r'0x[0-9a-f]+(?: <[^>]*>)?\s*$', 'a_%05x' % tv, rest)
    setopt(n == 2)
    out.append(lbl + (op if not rest else op + '\t' + rest))
open(OUT, 'w').write('\n'.join(out) + '\n')
print('wrote', OUT, 'lines', len(out))
