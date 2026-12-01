#!/usr/bin/env python3
"""Stage-3 PoC: symbolize the hardcoded control-flow jumps in span14056.S.

The byte-identical span14056.S already uses local labels (a_<addr>) for every
INTRA-span branch, but emits every jump whose target is OUTSIDE the span as a
literal `.2byte/.4byte` with the decoded mnemonic in a comment, e.g.

    a_14094: .4byte 0xbb7f50ef   /* jal   ra, 0x9c4a */

A literal keeps the span byte-exact but is HARDCODED: if any instruction before
it moves, the literal offset no longer reaches 0x9c4a. This transform rewrites
those literals into real symbolic jumps against absolute external symbols:

    .set s_9c4a, 0x9c4a
    a_14094: jal ra, s_9c4a

so the assembler/linker computes the displacement. Intra-span targets map to the
existing a_<addr> labels. Result:
  * default build: byte-identical to the original span (proved by verify-sym.sh)
  * after inserting an instruction: every symbolic jump auto-recomputes

NOTE (scope): this PoC symbolizes CONTROL FLOW only (the plan's "分支偏移/跳表").
The 17 auipc/addi PC-relative data-pointer pairs (RAM 0x2000xxxx) are left as-is
and are the next, bounded sub-task; they are listed in the generated report.

Offline static transform only; no hardware, no execution.
"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'span14056.S'
OUT = HERE / 'span14056_sym.S'
DEFSYM = HERE / 'externals.defsym'
SPAN_LO, SPAN_HI = 0x14056, 0x14c8a

# a_14094: .4byte 0xbb7f50ef   /* jal   ra, 0x9c4a */
LIT = re.compile(
    r'^(?P<lbl>a_[0-9a-f]+:)\s*\.(?P<sz>2byte|4byte)\s+0x[0-9a-f]+\s*'
    r'/\*\s*(?P<mn>c\.jal|c\.j|jal|j)\s+(?P<args>.*?)\s*\*/\s*$')
TARGET = re.compile(r'0x(?P<t>[0-9a-f]+)')

def sym_for(target: int) -> str:
    if SPAN_LO <= target < SPAN_HI:
        return 'a_%x' % target          # intra-span: existing local label
    return 's_%x' % target               # external: absolute symbol

def main() -> int:
    lines = SRC.read_text(encoding='utf-8').splitlines()
    externals: dict[int, None] = {}
    converted = kept = 0
    out = []
    for ln in lines:
        m = LIT.match(ln)
        if not m:
            out.append(ln)
            continue
        mn = m['mn']
        # Compressed external jumps (.2byte c.j/c.jal) cannot target an ABS symbol
        # at assemble time (the ±2KB displacement isn't known), so keep them literal.
        if m['sz'] == '2byte':
            out.append(ln); kept += 1; continue
        # last 0x.. before any '<' is the branch target
        head = m['args'].split('<')[0]
        tm = TARGET.search(head)
        if not tm:
            out.append(ln); kept += 1; continue
        target = int(tm['t'], 16)
        sym = sym_for(target)
        if sym.startswith('s_'):
            externals[target] = None
        # reconstruct operands: jal has rd, others just target
        if mn == 'jal':
            rd = m['args'].split(',')[0].strip()
            body = '%s\t%s, %s' % (mn, rd, sym)
        else:
            body = '%s\t%s' % (mn, sym)
        out.append('%s %s' % (m['lbl'], body))
        converted += 1

    # External jump targets are defined at LINK time (ld.lld --defsym), NOT in the .S.
    # An in-.S `.set`/ABS symbol would be resolved at assemble time against the
    # section-local (0-based) PC and emit no relocation, giving the wrong
    # displacement. Leaving them undefined makes the assembler emit R_RISCV_JAL,
    # which lld resolves against the final 0x14056-based address.
    DEFSYM.write_text(
        '\n'.join('--defsym=%s=0x%x' % (sym_for(t), t) for t in sorted(externals)) + '\n',
        encoding='utf-8')
    OUT.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print('converted_jumps=%d kept_literal=%d external_symbols=%d' %
          (converted, kept, len(externals)))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
