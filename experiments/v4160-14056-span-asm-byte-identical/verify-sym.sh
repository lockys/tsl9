#!/usr/bin/env bash
# Stage-3 PoC verification for span14056_sym.S (symbolized control flow).
#   Part A: unmodified symbolized span assembles+links byte-identical to the
#           original 0x14056..0x14C8A bytes (regression guard).
#   Part B: inserting one instruction mid-function still links, and the symbolic
#           jumps auto-recompute (external jal target + intra branch preserved).
# Args: <llvm-bin-dir> <ID-2966-V4.1.60-decoded.bin>
set -euo pipefail
TOOL="$1"; BIN="$2"; HERE="$(cd "$(dirname "$0")" && pwd)"; D="$(mktemp -d)"
cd "$HERE"
python3 symbolize_span.py >/dev/null
python3 - "$BIN" "$D/orig.bin" <<'PY'
import sys; b=open(sys.argv[1],'rb').read(); open(sys.argv[2],'wb').write(b[0xc056:0xc056+3124])
PY

# Part A — byte identity
"$TOOL/clang" -target riscv32-unknown-elf -march=rv32imac -mno-relax -c span14056_sym.S -o "$D/s.o"
"$TOOL/ld.lld" @externals.defsym --section-start=.text=0x14056 -o "$D/s.elf" "$D/s.o" 2>/dev/null
"$TOOL/llvm-objcopy" -O binary --only-section=.text "$D/s.elf" "$D/s.bin"
cmp "$D/orig.bin" "$D/s.bin" && echo "A: SYMBOLIZED-IDENTICAL (3124 bytes)"

# Part B — insert one c.nop after a_14060 and prove the jumps auto-adjust
python3 - "$D/_demo.S" <<'PY'
import sys
s=open('span14056_sym.S',encoding='utf-8').read().splitlines(); o=[]
for ln in s:
    o.append(ln)
    if ln.startswith('a_14060:'): o.append('\tc.nop')
open(sys.argv[1],'w',encoding='utf-8').write('\n'.join(o)+'\n')
PY
"$TOOL/clang" -target riscv32-unknown-elf -march=rv32imac -mno-relax -c "$D/_demo.S" -o "$D/d.o"
"$TOOL/ld.lld" @externals.defsym --section-start=.text=0x14056 -o "$D/d.elf" "$D/d.o" 2>/dev/null
"$TOOL/llvm-objcopy" -O binary --only-section=.text "$D/d.elf" "$D/d.bin"
SZ=$(wc -c < "$D/d.bin")
[ "$SZ" = 3126 ] || { echo "B: unexpected demo size $SZ"; exit 1; }
"$TOOL/llvm-objdump" -d --no-show-raw-insn "$D/d.elf" > "$D/d.dis"
# B1: the first external jal must still target 0x9c4a after the +2 shift
N=$(grep -c "jal	0x9c4a" "$D/d.dis" || true)
[ "$N" -ge 1 ] && echo "B: INSERT+2 LINKS (3126 bytes); external jal still -> 0x9c4a, jumps auto-adjusted"
# B2: the B0 jump-table pointer (auipc a4 %pcrel) must still resolve to 0x1A6A4
python3 - "$D/d.dis" <<'PY'
import re,sys
L=open(sys.argv[1]).read().splitlines()
def val(x): return int(x,16) if x.startswith('0x') else int(x)
for i,l in enumerate(L):
    m=re.match(r'\s*([0-9a-f]+):\s*auipc\s+a4,\s*(0x[0-9a-f]+)',l)
    if not m: continue
    pc=int(m.group(1),16); hi=val(m.group(2))
    for l2 in L[i+1:i+6]:
        m2=re.match(r'\s*[0-9a-f]+:\s*addi\s+a4, a4,\s*(-?0x[0-9a-f]+)',l2)
        if m2:
            lo=int(m2.group(1),16)
            t=(pc+(hi<<12)+lo)&0xffffffff
            if t==0x1a6a4:
                print('B: auipc data pointer still -> 0x1A6A4 (B0 jump table), %%pcrel auto-adjusted'); sys.exit(0)
            break
sys.exit('B2 FAIL: B0 jump-table pointer not preserved')
PY
