# R25 independent core and adapter review

Final result: the selected freestanding core contracts and the reviewed GH adapter pass the independent checks below. One reproducible adapter diagnostic defect was found, preserved as RED, fixed by the parent worker, and independently verified GREEN. No unresolved core branch, argument-width, timer arithmetic, load-granularity, cancellation-order, or selected adapter routing defect remains in this reviewed snapshot.

This review used only local static evidence and executions of the reconstructed host test programs. It did not execute/emulate the original BIN, contact a network service, install software, use a device, or modify product sources/frozen evidence. New reviewer sources and build outputs are confined to this `independent-core` directory.

## Reviewed inputs and evidence

- Runtime SHA-256: `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`; RV32+C base8000, 76,800 bytes.
- Fresh final R20 `native-core/audit.py --verify`: pass, 501 VAs, 77 independently decoded direct targets; fixed runtime, canonical listing, Python and r2 executable hashes unchanged. This verifies selected static evidence, not original behavior.
- R21 shared scheduler ABI and R23 independent review were used to derive [contracts.md](contracts.md).
- Final candidate `src/dnd_actions.c`: `3cfc6ff761d543eccfe4e86c5baa0f12ad0fd23c2e5eccf03220b205004ee206`.
- Final candidate `src/dnd_actions.h`: `8ae62af4a1ce863e864955a4bbc05c239723ef7a8271f6763338eef012dc8b7d`.
- Final candidate `src/general_helpers.c`: `147f50f7f1ef17d5e72170bd25c518bfc674adb2b39e2b70b2e96c4b94e0d266`.
- Final candidate `src/general_helpers.h`: `1588282a6216dde6ad7789eda622b0dc9e3c7e59937d9d4e0035d8cfafb7d0f8`.
- [final-receipts.json](final-receipts.json) contains 12 executed run receipts plus the final fresh R20 audit. A union of 41 test/source/header/script/native-tool paths matched its recorded pre-run hashes in the final post-run recheck. Each host runner also checked its own inputs immediately after execution.

## Finding F1, resolved: nested TRANSFER diagnostic collapsed to1716C

Before the fix, `general_helpers.c` executed the modeled13B5C body internally for170E2 event4. A HALT in that body's provider kept its deeper boundary, but `returned()` set only flow on TRANSFER. The freestanding caller consequently recorded outer native callsite1716C as the boundary.

Two closed-allowlist synthetic provider cases independently reproduced it:

1.13B5C mode0 reached ROM124 at81BA and that provider returnedTRANSFER. Required boundary81BA; pre-fix boundary collapsed to1716C.
2.13B5C mode0 received clock1000, committed GP+344=625, then reached native13160 at13BD6; that provider returnedTRANSFER. Required boundary13BD6 with the timestamp preserved; pre-fix boundary collapsed to1716C.

The otherwise identical HALT cases retained both correct deeper locations. Both MSVC C11 and C++17 runs produced3 groups,36 checks,2 failures. [bridge-red-receipts.json](bridge-red-receipts.json) retains the exact pre-fix input hashes and executable receipts; pre-fix GH source hash was `af1c466887dae2b87ad66eeef279601515b17dd3bd088be621a0a3426d0eb11e`.

The parent changed the modeled13B5C branch in `action_call`: when that body stops withTRANSFER and no recorded boundary, copy its actual last request callsite before returning to the freestanding caller. The existing deeper-boundary preservation then keeps it. The same independent tests now pass3 groups,36 checks,0 failures in each language mode. The failure assertions were retained.

## Executed final host verification

All host builds used MSVC14.44.35207, `/W4 /WX /Od`, C11 `/TC /std:c11` or C++17 `/TP /std:c++17`. Public test sources were compiled against the current candidate sources into this review directory; their product scripts/build folders were not edited or used for output.

| Suite | C11 | C++17 |
|---|---|---|
|Independent standalone core|11 groups /978 checks /0 failures|11 /978 /0|
|Independent GH adapter|3 /36 /0|3 /36 /0|
|Current public core|19 /612 /0|19 /612 /0|
|Current public actions|14 /10958 /0|14 /10958 /0|
|Current public freestanding|9 /472 /0|9 /472 /0|

The independent providers have closed target/argument-count allowlists. They reject opaque native16F4A/A212 and unexpected calls. Selected successful providers explicitly establish their synthetic memory effects. Timer returns may have unknown discarded scalar values, while flow must still be established.

Independent tests specifically confirm:

- Full raw32 enable/feedback, byte storage, admission-before-write, cfg7 low3, and no admission read on raw disable.
- ROM56 is called on admitted interval paths even with jitter disabled; knownFFFFFFFF is unsigned data. Unknown q proceeds with fresh jitter0 and halts before timers with jitter1.
- Exact arithmetic endpoints, max104000 converted ticks, and4190 ticks for n1/qFFFFFFFF/jitter1.
- A ROM56 provider can replace CFG_SLOT: pre-call n remains captured while post-call cfg4 comes from the new object. Read-provider mutation confirms the separate first/second cfg3 pointer loads.
-170E2 reads cfg8/cfg3 from one captured pointer after interval. A mutation during the cfg8 read cannot change the cfg3 object; mode1 clamp still passes3 to internal action. Selective consumed-bit masks do not demand unrelated config bits.
- Fresh task reads after event1 scheduling and first disable cancellation; full task event priority and raw high-bit remainder; guarded AB12 reads and internal A212 effects.
- ROM72 must establish flow/effects; ROM128 consumes known low8, acceptsFFFFFFFF, and uses newly established argc1 only. Fresh cfg6 may enter the admission gate after registration.
-1049A clears BFB4 before exact908E cancellation. Optional free precedes fresh task read; the task read precedes both word clears; ROM92 follows both clears. First match, callback0 equality, table exhaustion/no-match, mode retention, provider mutation, failed write prefixes, HALT, and stickyTRANSFER are covered.
- B57E enters interval internally and keeps16F80 failures. GH pairs preserve raw event arguments and external-feedback RAM mutations, and resolve13B5C to its modeled body.

Source review also confirmed `ram_bridge.c` excludes the five core entries from generic single-register DA routing, handles explicit core argument counts before that route, and retains the170E2 kernel bridge. The selected core ROM provider is authoritative: explicit HALT is not followed by fallback. ROM80/88/92 retain existing explicit feature/candidate routes when no typed provider is selected.

## Independently compiled RV32 objects

`verify_native.py` compiled the exact same `dnd_actions.c` using the installed NDK27 LLVM with `--target=riscv32-unknown-elf -march=rv32imac -mabi=ilp32 -mno-relax -ffreestanding -fno-builtin -Oz`, C11/C++17 as appropriate. An independent standard-library ELF32 parser and `llvm-readelf` agreed:

| Mode | Bytes | Object SHA-256 |
|---|---:|---|
|C11|7040|`14631a2f7e8b8e94cf25c9205656505a2f51db8c44d357e15c92ee40c447d286`|
|C++17|7476|`8b4bcae80bd54dd0ee8a1f137d22d6c31c5a59f01d52b0edce07388bf4570ecb`|

Both are ELF32 little-endian RISC-V `ET_REL`, entry0, with exactly four global C API exports: `da_init`, `da_recognizes`, `da_run`, `da_run_pair`. No undefined symbols or nonempty writable allocated sections were found. Each has one type19 `R_RISCV_CALL_PLT` relocation to the **defined** local-module export `da_run_pair`; it is not a missing external provider or a fully linked image.

## Limits of this result

Native9432 and13B5C remain explicit local primitive boundaries of the freestanding unit; the GH adapter supplies modeled13B5C and its existing9432 integration. ROM providers, authoritative memory, scheduler effects and physical I/O are still caller responsibilities. These checks do not verify a hardware ABI, ROM implementation, BSP, linker/startup/IRQ, BLE/Flash/CAN behavior, real timer units, linked native firmware, burnable OTA BIN, or device OTA acceptance. The ultimate original-hardware image objective remains incomplete.
