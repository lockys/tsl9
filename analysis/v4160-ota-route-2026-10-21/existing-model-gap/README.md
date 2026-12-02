# Existing OTA model and V4.1.60 implementation gap

This is a bounded source/version comparison, not an integration or hardware pass. No new model, compiler run, original execution or network operation was performed.

## Existing implementation confirmed from current files

`D/experiments/tsl9-contract-model/fixtures/evidence.json` pins BOOT SHA256 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb` (12,288 bytes, model base0x1000) and Runtime `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc` (76,800 bytes, model base0x8000). Both actual local payloads and all 21 fixture source ranges were rehashed successfully. Their per-image physical range unions are 3,698 and 1,812 bytes respectively. `inventory.json` records exact ranges and current source hashes.

The saved server verification calls that old Runtime offered version V4.1.00 and separately records a device registered as V4.1.60. Neither registration nor the shared model base establishes that old bytes are ID2966 V4.1.60. The latter source is the distinct fixed SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.

The existing model already contains substantial OTA behavior; it should not be recreated as if missing:

| Current old-model source | Implemented contract |
|---|---|
| `src/model.c:170-185` | Low-eight-bit control-length alias/token comparison; four 256-byte writes followed by 256 word comparisons. |
| `src/model.c:187-255` | U/S/W/E guards, BOOT/Runtime selection, big-endian page index, page limits95/27, alignment/copy boundary, reply and schedule control. |
| `src/model.c:256-315` | Independent BOOT UART I/S/W/E/G/R state machine, synthetic challenge/XOR transform and cumulative sum. |
| `src/model.c:316-371` | 55/7F framing, checksum, stale retained payload, GATT/UART timeout differences and callback effects. |
| `src/model.c:126-168` | Metadata selector/retry policy, five reads/writes, unknown 248-byte tail. |
| `src/flash_page.c:48-77` | Exact old page-helper primitive model with per-word accesses, MMIO polls, CSR0x800 mask136, status49, HALT/TRANSFER. |
| `src/ram_bridge.c:207-212,773` | Existing composition of page primitive, memory/knownness and outer OTA model. |

The current header already defines `TC_TRANSFER`, and `tests/test_flow.c:23-32` exercises propagation. Historical R16 transfer-flow red notes are not the current source state. Existing test sources were inspected, not rerun in this inventory.

The 11 existing fixture cases cover low8 length aliases15/271/527/783/1039; wrong/unknown identity; start echo and dropped TX; last valid/first invalid page; duplicate and reverse-order writes; word mismatch and unknown readback; helper stall; alignment/ROM-copy unknowns; metadata retry/unknown tail; E/callback effects; frame/timeout/checksum/stale storage; independent UART challenge; and reverse-order inert-payload replay of75 Runtime+12 BOOT pages. See `tests/test_contract.c:91-289`, `tests/test_flash_page.c:23-32`. These are synthetic host specifications, not original-device validation.

## Important V4.1.60 differences to implement

The following new PCs/behaviors were relayed by the parent from the two concurrent raw-source investigations. They are actionable comparison inputs; this scope will attach the workers' direct proof files when available rather than present relay as an independently decoded result.

| V4.1.60 raw-site report | Incompatible old behavior | Required readable contract |
|---|---|---|
| Handler9C4A..9E5C, W success9D22/9D24 ->9DF2/9DF4 ->9B8E | `model.c:242` produces a zero-length W ACK. | Page response9B8E allocates1026 bytes, writes big-endian index, copies1024 Flash bytes through nominal4004C, then sends W/R via8A56. Allocation failure is silent. Keep copy/TX/partial-effect boundaries. |
| W readback9D10/9D16, mismatch9E52 FF | `tests/test_contract.c:127-134` tests silent mismatch/no reply. | Preserve the actual new failure branch and response bytes; do not import old silent behavior. |
| New E strict length15/mode0/UID14 recheck | `model.c:243-249` checks active only and ignores E payload. | Revalidate every required E field before clearing active or scheduling200/400; unknown token/state cannot become success. |
| New R strict length16/token/read-page | `model.c:250-254` and old Runtime default range describe silent/auth-boundary R. | Model actual read-page command and its exact page/identity guards; separate it from UART R reset semantics. |
| New quarter wrapper9C0A, CSR0x800 mask136/status49 | Old `flash_page.c` has the concept but different source version and PCs. | Bind original V4.1.60 operation order, register inputs, all polls and prefix effects. Four normal-return quarters precede readback. |

The reported unchanged geometry (active flaggp+169; W length1026; BE16 page; alias0x08001000; page<=27; four256-byte quarters) still needs source binding to the new version. A matching constant alone is not cross-version equivalence.

Additional raw-site constraints relayed by the parent: UID helper92F2 returns **zero for match**, with nonzero exits at9D3E/9D9E/9DDE/9E18. This is a delegated raw result, not a Boolean1-success API. S reads its mode before the helper to form a local pair, then reads payload[0] again afterward; mutations by a returning provider must remain visible. W comparison loads Flash first and then the live source word, so a source snapshot would change alias behavior. Page-response9B8E uses nominal allocation40070, stores the two-byte index, delegates copy4004C, calls8A56(connection,command,buffer,1026), then tail-transfers through nominal40068 release. The suffix may halt/transfer or supply the eventual return; TX alone does not finish that contract.

The newly completed V4.1.60 `flash_contract.c::fc_write_registers` models **197BE**, the BLE-initialization-associated storage hook. It calls19764 after locking and intentionally has no CSR/status49 sequence. It cannot serve directly as OTA9C0A. The low-level backend/unknown/partial-effect design is reusable; the wrappers and their caller obligations must remain distinct. No OTA route is established by the candidate BLE storage-hook SDK layout.

## Highest-value next tests after source proof is fixed

1. W success must preserve the page index and1024 actual readback bytes in the1026-byte response. Exercise allocation refusal, opaque copy boundary, send refusal/HALT/TRANSFER and release ownership only as proved by original code.
2. Inject HALT/TRANSFER at every operation prefix of each quarter, then each readback position. Assert the exact executed prefix, active-state effects and new FF failure response; no invented rollback or ACK.
3. E lengths0/14/15/16 and token/mode failure, including retained RX bytes and unknown masks. Scheduling/active changes occur only on the proven branch.
4. R length/page/token boundaries and W/R shared page-response builder, with no conflation of BOOT UART R reset.
5. Preserve original unsigned arithmetic and alignment/alias semantics. Check page0/27/28/0xFFFF, big-endian order, unaligned source, duplicate/out-of-order page and partial known words. Reuse existing fixture ideas with new expected traces and source PCs, not old outputs.
6. Test UID raw result0/nonzero/unknown/HALT/TRANSFER, provider mutation between S's two mode reads, Flash-read mutation of the subsequently loaded source word, and all copy/TX/release prefixes. Do not assume any opaque callback preserves unproved registers or memory.

The stored BOOT image provides a genuine static comparison peer: OTA21BE..235C, GATT167E..1848, UART261A..29CE, Flash and startup/reset/handoff bodies are source-hash verified. It does not prove the current physical BOOT image, pairing with ID2966, resident ABI, Flash persistence/geometry/timing, power-loss recovery, IRQ behavior or a working hardware OTA session. A host replay of inert captured bytes proves only the declared model and backend behavior.
