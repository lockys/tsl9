#!/usr/bin/env bash
# Verify span14056.S assembles+links to the exact original 0x14056..0x14C8A bytes.
# Args: <llvm-bin-dir> <decoded.bin>
set -euo pipefail
TOOL="$1"; BIN="$2"; D="$(mktemp -d)"
python3 - "$BIN" "$D/orig.bin" <<'PY'
import sys
b=open(sys.argv[1],'rb').read(); open(sys.argv[2],'wb').write(b[0xc056:0xc056+3124])
PY
"$TOOL/clang" -target riscv32-unknown-elf -march=rv32imac -mno-relax -c span14056.S -o "$D/s.o"
"$TOOL/ld.lld" --section-start=.text=0x14056 -o "$D/s.elf" "$D/s.o" 2>/dev/null || \
  "$TOOL/ld.lld" --section-start=.text=0x14056 -o "$D/s.elf" "$D/s.o"
"$TOOL/llvm-objcopy" -O binary --only-section=.text "$D/s.elf" "$D/s.bin"
cmp "$D/orig.bin" "$D/s.bin" && echo "IDENTICAL (3124 bytes)"
