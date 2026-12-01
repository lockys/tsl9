#!/usr/bin/env bash
# Proof that a REAL source-span unit (boot-vectors) is symbolically linked, not
# frozen: its vector table holds R_RISCV_32 pointers to external handler symbols,
# so changing a handler's address auto-updates exactly its table entry.
#
# Unlike the 0x14056 span (a from-disassembly reconstruction that had literal
# .4byte jumps, since symbolized in ../v4160-14056-span-asm-byte-identical), the
# 73.7KB source spans were already built from real source units carrying 5296
# symbolic relocations (see analysis/stage3-source-span-symbolization-inventory.md).
# This script demonstrates that symbolic linking concretely on one such unit.
#
# Args: <llvm-bin-dir> <spans-build-dir>   (spans-build-dir = output of
#        scripts/build-source-spans.py, containing build/source/c and build/*.elf)
# Offline static only; no hardware, no execution.
set -euo pipefail
TOOL="$1"; SPANS="$2"; D="$(mktemp -d)"
O="$SPANS/build/source/c/boot-vectors/unit.o"
ELF="$SPANS/build/NOT-FLASHABLE-compact-source-layout-c.elf"
[ -f "$O" ] && [ -f "$ELF" ] || { echo "missing unit.o or linked ELF under $SPANS"; exit 1; }

# external (undefined) symbols the unit references
"$TOOL/llvm-readobj" --symbols "$O" | awk '/Name: /{n=$2} /Section: Undefined/{if(n!="" && n!="(0)")print n}' | sort -u > "$D/externs.txt"
# their resolved addresses from the real linked image
"$TOOL/llvm-readobj" --symbols "$ELF" | awk '/Name: /{n=$2} /Value: /{v=$2} /Binding:/{print n,v}' > "$D/syms.txt"
: > "$D/defsym"
while read -r s; do
  v=$(grep -m1 "^$s 0x" "$D/syms.txt" | awk '{print $2}')
  [ -n "$v" ] && echo "--defsym=$s=$v" >> "$D/defsym"
done < "$D/externs.txt"
echo "unit externals: $(wc -l < "$D/externs.txt"), resolved: $(wc -l < "$D/defsym")"

link() { "$TOOL/ld.lld" @"$1" -e tsl9_boot_entry_8000 "$O" -o "$2" 2>/dev/null; \
         "$TOOL/llvm-objcopy" -O binary --only-section=.rodata "$2" "$3"; }
link "$D/defsym" "$D/a.elf" "$D/a.bin"

# bump one handler symbol by +4; exactly its 4-byte table entry must change by +4
S=$(head -1 "$D/externs.txt"); V=$(grep -m1 "^--defsym=$S=" "$D/defsym" | sed 's/.*=//')
NV=$(printf '0x%x' $(( V + 4 )))
sed "s#=$V\$#=$NV#" "$D/defsym" > "$D/defsym2"
link "$D/defsym2" "$D/b.elf" "$D/b.bin"

python3 - "$D/a.bin" "$D/b.bin" "$S" <<'PY'
import sys
a=open(sys.argv[1],'rb').read(); b=open(sys.argv[2],'rb').read()
d=[(i,a[i],b[i]) for i in range(min(len(a),len(b))) if a[i]!=b[i]]
# exactly one 32-bit entry (<=4 contiguous bytes) changed, and by +4 as a LE word
if not d: sys.exit("FAIL: no change (entry is frozen, not symbolic)")
lo=d[0][0]; word_before=int.from_bytes(a[lo&~3:(lo&~3)+4],'little'); word_after=int.from_bytes(b[lo&~3:(lo&~3)+4],'little')
ok = (word_after-word_before==4) and all(dd[0]>>2==lo>>2 for dd in d)
print("entry @0x%x: 0x%08x -> 0x%08x (delta=%d), bytes changed=%d"%(lo&~3,word_before,word_after,word_after-word_before,len(d)))
print("PASS: boot-vectors table entry for %s auto-tracked +4 (symbolic pointer)"%sys.argv[3] if ok else "FAIL")
sys.exit(0 if ok else 1)
PY
