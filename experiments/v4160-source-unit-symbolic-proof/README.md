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

## Anchored auto-layout reproduces the image (removes the pinning)

`anchored-autolayout-poc.py <llvm-bin-dir> <spans-build-dir>` goes the last step: it replaces the
compact build's **pinned** per-section addressing (`scripts/build-compact-source-layout.py` emits
`.output_i 0x<start>` for every section, address taken from the name suffix) with an **anchored,
contiguous** layout — two runs placed back-to-back from each span base, no explicit addresses:

```
. = 0x8000;   .span0 : SUBALIGN(1) { KEEP(*(sec)) ... }   # address-ordered, gapless
. = 0x14c8a;  .span1 : SUBALIGN(1) { KEEP(*(sec)) ... }
```

Linked with `--no-relax` + the 6 numeric witnesses, it reproduces the spans byte-for-byte:

```
anchored auto-layout: bytes=73676 sha256=6b500560…389b3c7
PASS: anchored contiguous layout == pinned compact layout (selected_linked_sha256)
```

Why this is the layout-level stage-3 result: the addresses are no longer pinned — they fall out of
the section ORDER + sizes from the base. So if a unit grows (instruction inserted), every
downstream section shifts automatically and the units' existing symbolic relocations recompute,
while an unmodified build stays byte-identical. Together with the gapless proof and the per-unit
auto-adjust demo, the source spans are now insert-tolerant at the layout level — without any
per-section address pinning.

## Capstone: end-to-end insertion on the anchored layout

`anchored-insert-capstone.py <llvm-bin-dir> <spans-build-dir>` closes the loop. It builds the
anchored layout (baseline == `selected_linked_sha256`), then inserts **one 2-byte instruction**
(a `c.nop` in its own section) into span2 and re-links:

```
baseline anchored: bytes=73676 sha=6b500560…  OK
inserted  : total_bytes=73678 (base+2=73678) downstream_shifted_+2=True/1847 syms
            span1_addrs_fixed=True span1_refs_recomputed=True
CAPSTONE PASS: insert 1 instruction -> link resolves; 1847 downstream sections auto-shifted +2;
               span1 addresses fixed with its cross-refs to span2 auto-recomputed;
               unmodified baseline byte-identical (6b500560)
```

This is the stage-3 goal demonstrated end to end on the real 73.7KB source build: **don't modify ->
byte-identical to the firmware; insert one instruction -> the link resolves and every downstream
address auto-adjusts** (1847 tagged symbols move exactly +2; span1 stays put but its calls/branches
into span2 recompute). No per-section address was pinned; the addresses fall out of section order +
sizes from the span base.

Offline static only; no execution, no hardware; nothing here is flashable; semantics and
flashability remain unproved.

## Add a new feature to the firmware, keep existing (`build-modified-image.py`)

`build-modified-image.py <llvm-bin-dir> <decoded.bin> [--feature readonly-diag]` is the capstone
capability: it builds a MODIFIED firmware image from source by splicing the (optionally
feature-patched) `span14056_sym.S` dispatcher between the two **anchored** source spans, letting
span2 shift to absorb the growth:

```
image = span1[0x8000..0x14056] (anchored @0x8000)
      + span14056 (span14056_sym.S, patched)      <- grows by delta
      + span2[0x14c8a+delta..0x1ac00+delta] (anchored @0x14c8a+delta)
```

Cross-references auto-recompute: span14056 externals and the 3 span2-range witnesses get
`+= delta`; the aggregate's span1->span2 and span2-internal refs re-resolve via the anchored
`--no-relax` link.

- **No feature (delta=0): REGRESSION PASS** — reproduces the real BIN byte-for-byte
  (`sha256 0ee64183...`, 76800 bytes, entry byte `0x6f`). Proves the modified-build pipeline is
  faithful when nothing is added.
- **`--feature readonly-diag`**: adds a new read-only BLE command **0xAC** (a clean unused code
  bypassing the auth gate) whose handler returns a fixed marker in `a0` (no memory access, no call,
  no actuation). Verified by disassembly: `li a5,0xac; beq a1,a5,a_newdiag` routed at the top of
  the classifier (existing routing restored via `a5=0x55`); handler `a_newdiag: li a0,0xac;
  c.j a_14098` returns via the shared epilogue; existing command compares (A3/B0/C0/A7, 2x each)
  intact. Image = 76820 bytes (orig+20), entry byte `0x6f`.

From the current C source you can thus produce a BIN that **adds a new feature while preserving
existing functionality** — "preserve" = existing commands still route/run, not whole-image
byte-identity (the device does not verify the `0ee64183` digest).

### Caveats (hardware-gated; not done here)
- Offline byte-fidelity + link correctness only. The handler is never executed; its semantics/ABI
  and whether the module accepts/flashes the image are unproved.
- Flashing needs: entry byte stays `0x6f` (ok), per-page **sum8 recomputed** (the OTA layer does
  this), total <= page 95, and accepting that pages >=75 occupancy is unconfirmed (a 76820-byte
  image touches page 75). Confirm on a **spare module** only, with a golden backup + SWD rescue.
- The 1 compressed `c.jal 0x14cc8` stays literal; an edit must keep it in range.
