# A real source-span unit is symbolically linked (boot-vectors)

Companion to `analysis/stage3-source-span-symbolization-inventory.md`. That inventory showed the
73.7KB source spans already carry 5296 symbolic relocations. This directory proves it concretely on
one real unit, so the claim isn't just a relocation count.

`prove-unit-symbolic.sh <llvm-bin-dir> <spans-build-dir>` takes the `boot-vectors` unit object (its
`.rodata.tsl9_original_vectors` table holds `R_RISCV_32` pointers to 61 external handler symbols),
links it twice — once with every handler resolved to its real image address, once with one handler
bumped by +4 — and asserts that **exactly that one 4-byte table entry changes by +4**:

```
entry @0x24: 0x00018638 -> 0x0001863c (delta=4), bytes changed=1
PASS: boot-vectors table entry for tsl9_boot_18638 auto-tracked +4 (symbolic pointer)
```

So the entry is a symbol-relative pointer, not a frozen address: move the target and the table
auto-adjusts — the stage-3 property, already present in the real source units.

## Why this is an auto-adjust proof, not a byte-identity proof

Full standalone byte-identity for a single unit is **entangled with the pinned compact layout**:
the unit's own symbol values and section placement come from `src/compact-layout.json` (which pins
every unit's address to reproduce the exact image). Linking one unit in isolation does not know
those pinned values, so its self-referential words differ. Reproducing the exact image bytes
therefore needs the whole layout (`scripts/build-v4160-zero-opaque.py` → `0ee64183…`), not a
per-unit standalone link. This is the layout-level gap the inventory flagged: references are
already symbolic; making a single unit independently byte-identical-and-insertable requires moving
from the pinned layout to an anchored auto-layout.

Offline static only; no execution, no hardware; nothing here is flashable.
