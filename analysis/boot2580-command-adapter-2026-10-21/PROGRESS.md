# Selected BOOT command adapter: source to readable C/C++

This round adds `experiments/tsl9-boot2580-command-adapter` without modifying the
previous reconstruction, Flash engine, sealed source evidence or offline BIN.
`boot_command.c` provides numeric/live memory and named-callee requests for the
selected ID2580 BOOT command body. `boot_fp_bridge.c` composes program requests
with the actual existing FP_BOOT engine using FP_ADDRESS live source reads.

## What changed

The existing TC_BOOT model already had the broad W/U/S/E rules, shared source
on its normal aligned path, Flash-first comparison and metadata attempt behavior.
This round adds previously hidden numeric effects rather than replacing those
correct contracts: low-byte-first page reads, actual loaded4004C pointer, unaligned
source/prefix alias effects, UID helper raw return and post-helper live mode,
S's two pairs of scratch-word reloads, and distinct helper nonreturn boundaries.

The selected original source is12288 bytes with SHA256
`650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`.
Source evidence covers414 command bytes/144 instructions and bounded delegated
views, with18 raw operand mutation rejections. The normal BOOT parser source
address200090AC is aligned; unaligned copy is not claimed on every BLE update.

The adapter starts from an explicitly supplied post-prologue snapshot. It does
not implement original register frames, an ISA executor or physical C ABI.
Named-callee RETURNED contracts and synthetic memory are explicit assumptions.
HALT/TRANSFER retain the effective prefix; ignored numerical helper results do
not manufacture control return. Requests for responses/schedules are not evidence
that BLE transmitted or callbacks executed.

## Validation boundary

Final parent C11/C++17 receipts each pass11 groups/5515 checks and bind8 model
files, the exact original BOOT/proof and the3 actual legacy compilation inputs.
Tests cover live pointer/length reloads, raw identity result, unguarded E, W
readback order, overlap copy, partial-known guards, and provider/budget prefixes.
The initial missing implementation produced the expected3-symbol linker failure;
preliminary5512-check runs remain historical rather than current formal results.

Independent source/reuse/model reviews are retained in separate subdirectories.
The separate FP composition harness uses `boot_fp_bridge.c` and the actual
`flash_page.c`; a stub-only seam test must not be substituted for that evidence.
Its synthetic CSR/MMIO/Flash state remains a host assumption, not hardware I/O.
Delivery receipts separately show destination rebuild and protected-file readback.

## Full objective remains open

| Requirement | Evidence now | Status |
| --- | --- | --- |
| Readable C/C++ necessary functions | Existing bounded reconstructions, prior APK sender, new selected BOOT command adapter and Flash seam | Partial |
| Original image construction | Prior source-identical76800B ID2966 offline image, unchanged here | Offline image only; opaque original carriers remain |
| Original resident/startup provider | Numeric witness and conditional reference contracts | Physical resident/ABI unresolved |
| Memory/IRQ/peripheral compatibility | Raw source models; no verified physical mappings/frame producer | Unproven |
| Exact physical TSL9 hardware | Candidate evidence; no physical chip/PCB identification | Unproven |
| Installed BOOT/root/UID/metadata | Selected candidate body reconstructed; no installed-version or persistence evidence | Unproven |
| Original complete BLE OTA acceptance | APK sender and selected command effects separately modeled; transport, outer updater and full provider composition remain | Partial |
| BIN usable on original hardware | No original-hardware build/run or OTA acceptance evidence | Not achieved |

No network requests, real device identities, BLE/Flash hardware I/O, original
firmware execution or ISA emulation occur. The source-identical BIN remains
NOT-FLASH-VALIDATED. Further software work can compose the outer APK updater's
timers/stop/retry behavior and remaining selected BOOT identity/metadata/response
providers; physical gates require actual-device evidence and cannot be closed
by synthetic test counts or copied conditional ROM bytes.
