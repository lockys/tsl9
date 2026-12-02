# Independent receiver-side numeric compatibility review

**PASS for the bounded numeric receiver contract:** a 76800B Runtime at modeled base0x8000 consists of75 exact1024B pages, indexed0..74. The retained BOOT receiver accepts that index range and computes the corresponding Flash alias addresses. This is an offline static result, not hardware/OTA acceptance.

This review checked current `D/experiments/tsl9-contract-model/src/model.c`, saved BOOT/Runtime binaries and dispatch text. It compared every instruction-byte row of the three requested dispatch files against the saved binaries:206 BOOT GATT rows,428 BOOT secondary rows and175 Runtime rows, all equal. A separate bounded check compared saved BOOT parser and Runtime wrapper rows, and decoded the parser length bounds directly from binary. Own Python integer decoding exhaustively checked all65536 possible16-bit page numbers against the observed unsigned bound expression. No C-model test suite, target execution, emulation, network, hardware or D mutation occurred. Only this review directory was written.

## Exact page and address contract

| Receiver route | Accepted page numbers | Address for page p | Highest page end, exclusive |
|---|---|---|---|
| BOOT GATT `W` |0..95|`0x08008000 + p*1024`|0x08020000|
| BOOT secondary/UART `W` |0..95|`0x08008000 + p*1024`|0x08020000|
| Runtime GATT `W` |0..27|`0x08001000 + p*1024`|0x08008000|

BOOT constructs `((p + 0x20020) << 10)` and rejects when unsigned `(address + 0xF7FF8000)` exceeds0x17F00. Thus page95 has start offset0x17C00 and passes; page96 has offset0x18000 and fails. Runtime constructs `((p + 0x20004) << 10)` and rejects unsigned `(address + 0xF7FFF000) > 0x6F00`, giving exactly0..27. The comparison limits constrain page starts, not the page-end address. There is no16-bit-page arithmetic wrap that creates additional accepted indices.

Binary anchors: BOOT0x2202..0x2240 (active flag, exact1026B length, endian conversion, address and bound); BOOT secondary0x28EA..0x2920 (session2, equivalent address and bound); Runtime0x9BF0..0x9C2C. Current C captures the same contract at model.c223,226–227 and290,292–293.

For this candidate:

- First page0: alias `[0x08008000,0x08008400)`; modeled VA `[0x8000,0x8400)`.
- Last page74: alias `[0x0801A800,0x0801AC00)`; modeled VA `[0x1A800,0x1AC00)`.
-75×1024=76800 exactly; no short final page or padding is required.
- `0x08000000 + modeled_VA` is the receiver's numerical Flash-alias relationship. Physical alias validity on the actual MCU is unproved.

The75 Runtime pages fit the BOOT route. The current Runtime `W` handler targets the BOOT region and accepts only28 pages; it is not the direct receiver for this Runtime image.

## GATT start, write and finish conditions

The canonical start payload is15B: one mode byte followed by the receiver's exact14-byte identity. No actual identifier was read, printed or included in these reports.

1. When currently in Runtime, `U` (`0x55`) with canonical payload `mode1 + matching UID14` requests transition toward BOOT. UID comparison must pass. Runtime schedules nominal200/400 delay actions for disconnect and metadata-select/reset. This is a request path; successful callback execution, reset and reconnection are not established here. BOOT's `U` returns its own result0 after matching identity and is not the BOOT write-session start.
2. In BOOT, `S` (`0x53`) requires mode1 and matching UID14. It sets active state, cancels startup and requests metadata selection2. Wrong mode or failed identity clears active state and replaces response payload byte0 with0xFF. Runtime's separate `S` uses mode0 and starts a BOOT-region write session. Model.c194–218 and binary BOOT0x229E..0x231C / Runtime0x9C8A..0x9D36 capture this distinction.
3. `W` (`0x57`) requires active state and **n==1026**. The payload is two-byte big-endian page index plus1024 page bytes. BOOT0x2208 and Runtime0x9BF6 load1026 and the following branch rejects unequal lengths. The current frame parser accepts a payload length **n<=1040**: BOOT0x17D8/0x17DC branches to state-clear0x17E8 when n>1040; Runtime0x8C84/0x8C88 branches to0x8C94. Therefore a1026B payload is within the parser bound. Frame overhead is6B (`55 7F`, command, two length bytes, final checksum), so the complete `W` frame is1032B; the wire length field counts1026 payload bytes, not the1032B frame. The parser's checksum sums command, length bytes and payload modulo256. Parent's independent API/page review is the source for actual package bytes; this receiver review did not construct or transmit them.
4. A successful `W` response is conditional on four256B programming calls returning and every4B readback matching all1024 source bytes (BOOT0x2260..0x229C; Runtime0x9C4C..0x9C88; model.c174–184). A mismatch does not produce this success response.
5. `E` (`0x45`) requires active state, clears it, schedules BOOT disconnect0x192C at nominal200 delay and APP jump request0x20E2 at nominal400 delay, then requests an empty `E` response. The eventual APP jump target is modeled0x8000. Runtime's separate `E` schedules disconnect0x8E12/reset0x99C6. This core has no explicit full-image hash, expected75-page count, sequence-completion or identity recheck in `E`; this absence does not establish physical safety or update integrity. Binary BOOT0x231E..0x235A / Runtime0x9D38..0x9D74; model.c243–249,360 onward.

The UID helper compares all14 bytes and returns success only on equality: BOOT0x1C82..0x1CC2 and Runtime0x92D0..0x9310. The caller passes `(n-1)&255`, so the exact observed length predicate is `uint8(n-1)==14`, not strictly n==15. With the observed1040B parser ceiling, congruent lengths15,271,527,783,1039 satisfy that length-only predicate; mode and all14 identity bytes must still match.15B is the canonical payload. No alternate-length behavior is used or tested here. The receiver constructs its14-byte value through two ROM-copy calls of8B and6B from fixed UID source addresses; treating it as an arbitrary generic12-byte MCU UID would be incorrect. Actual device identity values and successful comparison remain unknown.

## Secondary transport and unresolved execution effects

BOOT secondary/UART has the same numeric Runtime page limit but a different session contract. `I` initializes identity-derived dynamic state; `S` requires session1 and the valid dynamic key, then enters session2; `W` requires session2 and transforms the1024 page bytes before programming; `E` requires session2 and the correct dynamic-key XOR accumulated decoded-byte sum before session3/ACK and a scheduled jump request. Its parser payload bound is1026. Raw GATT packets are not interchangeable with this transport. No actual session key or identifier was read or produced.

RAM pointer validity, alignment correction and ROM-copy effects are not proven by packet/page arithmetic. The `W` path aligns payload address down if necessary and calls the ROM-copy vector at0x4004C for1024B; model.c228–240 explicitly models unknown-copy/overlap effects. The programming helper's ROM/Flash behavior, busy/return behavior, actual erase/program persistence, readback values and ACK transmission all remain unverified on hardware. The C model preserves such unknown backend outcomes; it is not a physical Flash implementation. Callback scheduling, disconnection, reset/jump and startup acceptance remain conditional too.

No result here establishes device model, resident ROM ABI, valid RAM/stack, missing272B lookup-provider extent, BOOT/ROOT supply, flashability or OTA success. `target_ready=false`, `ota_verified=false`, `physical_flash_alias_proved=false`, `UID_acceptance_verified=false` remain explicit. This review proves only that the candidate's75-page numerical shape fits the retained BOOT receiver's observed bounds and packet-size contract.

## Evidence and reproducibility

`review.json` records source hashes, byte-row checks, numeric bounds, command/identity conditions and source-line anchors. `parser-review.json` records the independently decoded1040B parser limits,1026B payload and1032B frame relationship. The two adjacent `inspect-*.py` scripts reproduce these bounded read-only checks and refuse to overwrite existing review receipts. They do not import or execute the C model or target code.

Primary SHA256 identities:

- `model.c`: `0be3fed1391946a0b326d7d7faa6ae37b0944d165b4fad959a369d4b75849895`
- BOOT12288B: `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`
- Runtime76800B: `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`

All requested dispatch-file hashes and additional parser/wrapper source hashes appear in the JSON receipts. R2 was used only for bounded static disassembly of UID helper and Runtime parser instructions; no identifier source memory or target state was accessed.
