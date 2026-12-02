# R44 CAN / SPI transmit reconstruction plan

**Goal:** Implement both existing native transmit routes reached from RF C612 in C11/C++17, preserving original gates and timing. This advances the original firmware/BLE BIN goal; bootable or flashable output is not yet proven.
**Architecture:** Add target_can_transmit.c/.h and its static native verifier. Share original81B0 and129D8 through two strong hidden same-body aliases in existing target_peripherals.c. Keep C28C output record as explicit data UND; do not allocate/guess RAM.
**Spec:** fixed Runtime V4.1.00 SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc and R43 current manifest a72e130adfb3f618e3c879e801ba6affbfb2e4cd1335a60e0ef95ae5520dcb49 (249files/184model inputs).
**Tools:** existing Clang18/LLD RV32IMAC_Zicsr ILP32, r2 read-only disassembly, own host ELF parsers. No package/network changes.

## Scope

Seventeen complete native bodies,1728B/616instructions:
8202..8214,8214..823E,8518..85C0,C544..C612,C612..C634,C634..C646,12864..128BA,1660A..16652,16652..166B2,166B2..16708,16708..16750,16750..167A4,167A4..167F0,167F0..1687E,1687E..168C4,168F0..169E6,189F8..18ACC (right endpoints excluded).

The 8518 entry needs a documented fresh resync: canonical8516 is a4B illegal decode overlapping actual2B8518 li t1,15. Fresh pDj168 yields55 contiguous instructions ending exactly85C0; do not change shared canonical input/hash. The two AUIPC t0,0 sites8548/85A6 are local computed-store arithmetic, not external HI/LO pairs; preserve exact raw instructions and both computed jump bases. One external PC pair atC628 targets2000C28C. Total35 direct edges include original2B C.JAL(s), whose widths/rd require exact relocations.

C28C is600B after existing CAN slots C034, outside the explicit32x12B nominal slot span. Keep a separate UND; original unconstrained ROM copy lengths do not justify new bounds or aliases. Do not infer caller record lifetime, ROM effect, controller type/operating state or physical bus behavior.

## Authorized execution and exclusions

Offline only; no original/rebuilt-target execute or emulate, network, uploads, API, hardware, BLE/CAN/UART/SPI/Flash operation. Static compilation/data inspection only. No UID/VIN, secret13EFC/13F00, dispatcher13E6A,19736/18CAA,935C/9312/9298,87C4/85E2 bodies. Preserve all prior sealed evidence and user product edits. No dummy callees or guessed data to force linking. MCU/ROM/RAM/IRQ/stack, V4.1.60 differences, full versus hybrid architecture, final link and physical OTA remain unproven.

## Work and evidence

- Freeze249-file baseline with8 overwritten-file backups; create exact new model-root stage.
- Confirm17 fresh raw ranges/canonical bytes, explicitly admit only the8518 first-instruction resync.
- Write true failing two-language equality tests, save RED source/actual receipts.
- Implement all17 C/C++ bodies; preserve unbounded raw lengths, alignment/computed jumps, reads after calls, byte loops and return registers.
- Test two missing-alias REDs and GREENs; prove GLOBAL/HIDDEN STT_FUNC aliases at same section/value/size, no duplicate body.
- Verify15-object platform, old146physical/149FUNCnames, all allocatedRO353B/vector82/62; only peripheral raw container should intentionally change for aliases, other13 old raw hashes unchanged.
- Independent scopes below examine body/data/ROM contracts and final native platform from fresh bytes.
- Update product docs/evidence with facts/inferences/unknowns; guarded copy254files/187inputs to requested root; actual destination checks and sealed delivery audit. Do not claim a BIN.

## Independent ownership (REA Step6)

- independent-transmit-front:7bodies8202,8214,C544,C612,C634,12864,189F8; peer10bodies metadata only. Check packet scratch/output record/data mutation, gate/standard-controller ABI, callback/copy lengths.
- independent-spi-flow:10bodies8518,1660A,16652,166B2,16708,16750,167A4,167F0,1687E,168F0; peer7metadata only. Check8518 resync/PC-computed stores, bounded byte polls versus time waits, stack partial writes, fresh status and old clock/CAN aliases.
- Parent owns production and publication; workers author only their respective R44 evidence folders. No final seal until native source freeze and explicit actual product phase.
