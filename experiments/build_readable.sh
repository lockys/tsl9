#!/usr/bin/env bash
# Build the readable-C reconstructions for RISC-V (rv32imac), the same target as the original v4.1.60 image.
# Two modes:
#   (default)  compile every reconstruction to a .o object  (c/c++ -> object)
#   --bin FILE link one reconstruction + a freestanding stub into an ELF and a flat binary (c/c++ -> bin)
#
# The readable C files are per-function structural reconstructions that take their callees through an `env` struct of
# function pointers. They compile and link cleanly for rv32imac, but they are NOT a byte-identical rebuild of the
# original firmware: behavioural equivalence to the original BIN is established by the rv.py differential tests, not by
# recompilation. The --bin mode therefore produces a demonstration image (stub callbacks), proving the C -> bin path.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CLANG="${CLANG:-$(ls "$HOME"/AppData/Local/Android/Sdk/ndk/*/toolchains/llvm/prebuilt/*/bin/clang.exe | head -1)}"
BINDIR="$(dirname "$CLANG")"
OBJCOPY="$BINDIR/llvm-objcopy.exe"
CFLAGS="-ffreestanding -nostdlib -target riscv32-unknown-elf -march=rv32imac -Os -Wall -Wextra -Werror -fdeclspec -Wno-ignored-attributes"
OUT="$ROOT/experiments/build-out"; mkdir -p "$OUT"

if [ "${1:-}" = "--bin" ]; then
  SRC="$2"; base="$(basename "${SRC%.c}")"
  # a freestanding stub entry so the reconstruction links into a standalone image
  printf 'void _start(void){ for(;;){} }\n' > "$OUT/_stub.c"
  "$CLANG" -std=c11 $CFLAGS -c "$OUT/_stub.c" -o "$OUT/_stub.o"
  "$CLANG" -std=c11 $CFLAGS -c "$SRC" -o "$OUT/$base.o"
  "$CLANG" -std=c11 $CFLAGS -fuse-ld=lld -Wl,-e,_start "$OUT/$base.o" "$OUT/_stub.o" -o "$OUT/$base.elf"
  "$OBJCOPY" -O binary "$OUT/$base.elf" "$OUT/$base.bin"
  echo "built $OUT/$base.elf and $OUT/$base.bin"
  exit 0
fi

n=0
for f in "$ROOT"/experiments/v4160-*-readable/*.c; do
  for pair in "c11:c" "c++17:c++"; do
    std="${pair%%:*}"; lang="${pair##*:}"
    "$CLANG" -std="$std" -x "$lang" $CFLAGS -c "$f" -o "$OUT/obj.o"
  done
  n=$((n+1))
done
echo "compiled $n reconstructions to rv32imac objects (c11 + c++17), 0 failures"
