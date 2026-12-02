# ID2966 IRQ, memory and clock source contract

This scope contains offline static evidence and a suggested semantic interface. It does not add a firmware provider, native BIN, physical platform result or target execution. All addresses use the unchanged V4.1.60 ID2966 image mapped at `0x8000`.

`contract.json` binds the original image and the current 640-allocation/8107-RELA C/C++ artifacts. Fresh r2 disassembly, raw field parsing, local CFG traversal and actual ELF/witness byte checks passed. The clock capture is exactly `[0x1874A,0x18834)`: 234 bytes, 93 instructions, 33 MMIO sites, 10 stack memory sites and seven semantic control relocations. All captured instructions are locally reachable, including the tail after RET. No target instructions are executed or interpreted.

## Source-bound clock behavior

The source accesses four-byte words at `0x40021000`, `+4`, `+8`, and frame `SP+8/+12`. The frame is allocated by subtracting 16 from the caller's SP. These are numeric addresses, without a host pointer cast.

- `187A0` encodes `C.LUI a4,1`, giving the comparison **4096**. `1875E` instead creates **0x20000**, the status mask at `187A4`. The two values have different roles.
- `187A2` samples status, `187A6` stores the masked word to frame+12, `187A8/187AA/187AC` reads/increments/writes frame+8, and `187AE` freshly reads frame+12 before the branch. Only if that value is zero does `187B2` freshly read frame+8 for the comparison. A simple 4096-sample bound assumes no external mutation of the initialized stack counter. The semantic interface must retain the actual stack transactions.
- `187BC` freshly reads status after the poll. `187BE/187C2` test its bit 17; the earlier poll snapshot cannot choose this path. The clear path is the captured `18830` store-zero followed by `18832 -> 187CA`. `187CA` then freshly reads frame+12 and compares it with one at `187CE`.
- `187D6 -> 187DE` and `187E0 -> 187E2` are two distinct fresh reads and unchanged-value writes. The source constructs `0xFFC0FFFF` before those writes but applies it only at `187EE`, followed by the write at `187F0`. Moving the AND earlier changes observable transactions.
- `187E4/187EA` read then OR `0x400`; `187EC/187F0` read then AND `0xFFC0FFFF`; `187F2/187FA` read then OR `0x00290000`. All are separate transactions. All 15 MMIO write relations are recorded in the machine contract.
- The `18806/1880C` loop polls bit 25 without a source iteration limit. `18824/18828` polls `(read & 12) == 8`, also without a source iteration limit. A host observation budget is a model boundary, not a firmware timeout or a hardware failure result.
- `1882C` restores SP by 16 and `1882E` returns. This source never writes `a0`; it does not define a clock-success return value.

The contract lists I/O sites in increasing source-PC order. That list is not a single runtime trace: branches, repeated reads and the post-RET cold tail retain their own CFG order. Ten semantic contract counterfixtures are actually passed through the field/sequence gate and rejected. They are host-side contract mutations, **not** mutated target executions or ELF fixtures.

## Reset and memory constraints

Raw AUIPC/own-low fields establish GP `0x20004000`, SP `0x20010000`, initializer `0x1AB60`, BSS end `0x2000C958`, vector capture base `0x8038`, and main `0x9008`. The existing real NOBITS OBJECT is 35160 bytes at `[0x20004000,0x2000C958)`: 128 initialized bytes and 35032 zero-filled bytes. SP remains a size-zero numeric address symbol, not an allocated stack provider.

The numeric gap from BSS end to initial SP is `0x36A8` bytes. It is not evidence for usable stack/heap capacity. Given this SP, the clock's two frame words would be at `0x2000FFF8/0x2000FFFC`, outside the established NOBITS carrier. Real SRAM extent, reserved areas, aliasing, stack safety, concurrent access and interrupt nesting remain platform obligations.

Reset writes CSR `0xBC0 = 31`, CSR `0x804 = 3`, ORs `0x1888` into CSR `0x300` (MSTATUS), writes `0x803B` to CSR `0x305` (MTVEC), calls clock, writes the numeric main address to MEPC and jumps to unresolved resident `0x40000`. Vendor CSR semantics and MTVEC mode 3 are not proved by those numbers. No assumption of excluded interrupt interleaving is introduced.

## Captured IRQ evidence and interface limits

The vector address is a NOTYPE size-zero symbol at the start of a real 328-byte captured RO view `[0x8038,0x8180)`. The 82 stored words contain 62 nonzero words; the last nonzero index is 69 and the final 12 words are zero. Neither those counts nor the following code boundary proves a complete hardware vector table or IRQ count.

- `18734` and `18738` are independent four-byte MRET stubs; `1873C` is a two-byte self-loop.
- `[1873E,1874A)` loads `*(uint32-address 0x20000004)` at `18742`, calls its value at `18744`, then reaches MRET at `18746`. The stored callback value and its lifetime/ABI are unknown.
- `[8448,8496)` does not allocate its own frame. It ORs 32 into CSR `0x804` at `844C`, loads frame word zero at `8450`, writes it to MEPC at `8452`, restores registers, adds 128 to SP at `8490` and MRETs at `8492`. A producer of that incoming 128-byte frame is required and has not been identified here.
- `[8498,851E)` allocates 128 bytes itself and saves/restores registers, but does not itself write a saved MEPC word at frame offset zero. `84D4` computes **GP+384 = 0x20004180**, `84D8` loads the callback from there and `84DA` JALRs it (return PC `84DE`). This is not a RAM-zero callback source. SP is restored at `8518`, then MRET at `851A`.

An ordinary C interrupt declaration cannot be substituted for these two different frame contracts without proving the vendor entry/return conventions, CSR meaning and actual frame producer. The saved raw instructions are included so that a later backend can bind an explicit contract without treating candidate SDK names as original ABI facts.

## Archived candidate documentation

`source-map.json` records exact local bytes/hashes, archived upstream URLs and source line spans. The local WCH header places RCC at `0x40021000`, names the matching status masks, and defines HSE startup timeout as `0x1000`. Its `RCC_TypeDef` lays out CTLR/CFGR0/INTR at offsets 0/4/8. Its candidate `PPRE1_DIV2`, `PLLSRC_HSE` and `PLLMULL12` values help name source bit operations; they do not establish actual oscillator frequency, divider state, source selection success or silicon identity.

The candidate header has conditional D8W declarations and defaults to another selection if no variant macro is supplied. The core header's CSR `0x804` bit-1 nesting comment supports a candidate interpretation only; it does not specify this target's CSR `0xBC0`, mode-3 dispatch or exception frame producer. A local evaluation-board PDF, physical page 4, shows CH32V208WBU6, and its saved render was visually inspected. That is a WCH reference-board fact, not a TSL9 board/BOM identification. Failed local datasheet downloads are JSON error bodies and are not memory-capacity datasheets.

The missing primary evidence remains actual chip/board identity, physical SRAM/flash capacity and reservations, actual oscillator/routing, vendor interrupt entry/return contract, resident implementation and hardware clock behavior. No clock frequency, physical readiness or OTA compatibility is inferred.

## Recompute

From the workspace root:

```powershell
python apk-analysis/tsl9-v4160-platform-contracts-2026-10-21/irq-memory/inspect-platform.py --check
```

This rederives both JSON files from pinned inputs, verifies all four sealed members by hash/size, and does not write files. The checker invokes only read-only r2 disassembly and host ELF/field parsing. Parent clock-model host replay and publication/delivery checks are separate agents' scopes and are not claimed here.
