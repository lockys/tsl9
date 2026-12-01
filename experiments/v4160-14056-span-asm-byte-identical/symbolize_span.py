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

It also symbolizes the 17 auipc/lo PC-relative data-pointer pairs: each

    a_140ba: auipc a5, 0x1fff8
    a_140be: addi  a5, a5, 0x6da      # -> absolute 0x2000c794

becomes a %pcrel_hi/%pcrel_lo pair against a link-time symbol, so the pointer
auto-recomputes when code shifts (same mechanism as the jumps):

    a_140ba: auipc a5, %pcrel_hi(s_2000c794)
    a_140be: addi  a5, a5, %pcrel_lo(a_140ba)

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

    # --- auipc/lo PC-relative data pointers -> %pcrel_hi/%pcrel_lo -------------
    # An auipc rd,HI followed by a lo instruction using rd (addi rd2,rd,LO or a
    # load/store with LO(rd)) forms an absolute pointer: target = pc + (HI<<12) +
    # sign12(LO). Rewrite to %pcrel_hi(s_<target>) / %pcrel_lo(<auipc-label>) so
    # the pointer auto-recomputes after a shift. s_<target> is link-time --defsym
    # (same reason as the jumps: an ABS .set would be resolved assemble-time).
    AUIPC = re.compile(r'^(?P<lbl>a_[0-9a-f]+):\s*auipc\s+(?P<rd>\w+),\s*'
                       r'(?P<hi>0x[0-9a-f]+|\d+)\s*$')
    def lo_addi(R): return re.compile(
        r'^(?P<lbl>a_[0-9a-f]+):\s*(?P<mn>addi)\s+(?P<rd2>\w+),\s*%s,\s*'
        r'(?P<imm>-?0x[0-9a-f]+|-?\d+)\s*$' % R)
    def lo_mem(R): return re.compile(
        r'^(?P<lbl>a_[0-9a-f]+):\s*(?P<mn>lw|lh|lhu|lb|lbu|sw|sh|sb|flw|jalr)\s+'
        r'(?P<rd2>\w+),\s*(?P<imm>-?0x[0-9a-f]+|-?\d+)\((?P<base>%s)\)\s*$' % R)
    def s12(v): return v - 0x1000 if (v & 0x800) else v
    auipc_pairs = 0
    consumed: set[int] = set()
    n = len(out)
    for i in range(n):
        ma = AUIPC.match(out[i])
        if not ma:
            continue
        rd = ma['rd']
        hi = int(ma['hi'], 16) if ma['hi'].startswith('0x') else int(ma['hi'])
        pc = int(ma['lbl'][2:], 16)
        lo = kind = None
        for j in range(i + 1, min(i + 7, n)):
            if j in consumed:
                continue
            mj = lo_addi(rd).match(out[j]) or lo_mem(rd).match(out[j])
            if mj:
                lo, kind, loj = mj, mj['mn'], j
                break
            if re.match(r'^a_[0-9a-f]+:\s*\w+\s+%s,' % rd, out[j]):
                break   # rd overwritten before any lo use -> not a pointer pair
        if lo is None:
            continue
        imm = int(lo['imm'], 16) if 'x' in lo['imm'] else int(lo['imm'])
        target = (pc + (hi << 12) + s12(imm & 0xfff)) & 0xffffffff
        sym = 's_%x' % target
        externals[target] = None
        out[i] = '%s: auipc\t%s, %%pcrel_hi(%s)' % (ma['lbl'], rd, sym)
        if kind == 'addi':
            out[loj] = '%s: addi\t%s, %s, %%pcrel_lo(%s)' % (
                lo['lbl'], lo['rd2'], rd, ma['lbl'])
        else:
            out[loj] = '%s: %s\t%s, %%pcrel_lo(%s)(%s)' % (
                lo['lbl'], lo['mn'], lo['rd2'], ma['lbl'], lo['base'])
        consumed.add(loj)
        auipc_pairs += 1

    # External jump targets are defined at LINK time (ld.lld --defsym), NOT in the .S.
    # An in-.S `.set`/ABS symbol would be resolved at assemble time against the
    # section-local (0-based) PC and emit no relocation, giving the wrong
    # displacement. Leaving them undefined makes the assembler emit R_RISCV_JAL,
    # which lld resolves against the final 0x14056-based address.
    DEFSYM.write_text(
        '\n'.join('--defsym=%s=0x%x' % (sym_for(t), t) for t in sorted(externals)) + '\n',
        encoding='utf-8')
    OUT.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print('converted_jumps=%d kept_literal=%d auipc_pairs=%d external_symbols=%d' %
          (converted, kept, auipc_pairs, len(externals)))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
