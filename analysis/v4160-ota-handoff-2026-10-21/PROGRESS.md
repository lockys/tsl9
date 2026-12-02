# OTA handoff round: reconstructed APK sender and remaining target gates

The new readable implementation is `experiments/tsl9-apk-tx-contract/src/apk_tx.c`
and its public header. It compiles as both C11 and C++17. It models original APK
1.2.7 sender framing, chunk snapshots, shared queue replacement, callback effects,
retry threshold, live endpoint fields and UID-byte helper. It has no BLE backend.

The original source chain was reread from the48,067,278-byte APK
SHA256 `10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee`,
its76-member wxapkg and appservice. `tx-source` retains21 exact source ranges,
`updater-flow`42 bounded source literals. The selected BOOT remains candidate
ID2580 SHA256 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`.
None of these was executed. There were no vendor requests, actual UID packets,
device connections, Flash writes or hardware execution in this round.

## Confirmed within source boundaries

- `tx-source/exact-source.json`, `ble.tx` at appservice120075..120529:
 55 7F / command / low16 big-endian length / payload / sum8. Initial usable MTU20,
 cap244. A nonpositive usable MTU cannot progress through the chunk loop.
- `ble.txData-definition`120531..120910 and `ble.txCallback-definition`
 120911..121179: callbacks use the current shared queue. Older outstanding writes
 are not isolated when a later call replaces it. Success increments index before
 checking connectivity; connected failure preincrements retryCount and only
 resends below10. No completion/failure propagation to the outer updater occurs
 in those selected functions. The failure branch lacks an index guard.
- `updater-flow/updater-flow.json`: outer Write and Read have different timers.
 Write increments retry on each attempt; the Read timer only invokes SendRead,
 so no reply can leave that retransmission running without a retry increment.
 S mismatch calls an error UI path without stopping the existing timer.
 UpgradeEnd sends E without clearing it. An active E response first stops the
 updater, without validating its payload. These facts are not yet a complete
 reconstructed outer state machine.
- `boot-acceptance/facts.json`: candidate ID2580 accepts numeric W page indices
0..95. ID2966's76,800-byte source image fits75 pages0..74 at the software address
calculation `0x08008000 + page*1024`. Each accepted page delegates four256-byte
operations and compares fresh Flash words with live source words. This shape
check does not establish the installed BOOT or physical Flash implementation.
- Stored modern API page metadata belongs to the older Runtime image, not the
ID2966 candidate. It cannot validate a newly packaged ID2966 OTA transfer. The
displayed24hex device ID also cannot recover the helper's full14-byte input.

## Validation and interpretation

The initial sender tests compiled but failed to link because the seven new
sender functions did not yet exist. After implementation, final C11 and C++17
host runs each pass15 groups/131 checks. Previous128-check receipts are preserved
as historical pre-refinement evidence. The added checks stop observation after
a source nonprogress loop; this host-only stalled flag is not APK recovery code.
The synthetic suite tests overlapping transfers, delayed callbacks, retry and
disconnect ordering, length wrap, MTU boundaries and UID helper inputs. It also
feeds encoded chunks into the unchanged bounded APK receive reconstruction.

Read-only original-source replays pass: TX21 sections/eight source negatives,
outer updater42 sections/ten negatives, selected BOOT/eight raw operand negatives.
These are source predicates and host model behavior, not original-runtime tests.
The clean empty W acknowledgement can reach the APK's onebyte0 shortcut, so
passing that shortcut must never be presented as verified Flash readback.

## Full objective audit

| Requirement | Current evidence | State |
| --- | --- | --- |
| Readable C/C++ necessary functions | Prior bounded models plus this sender; current host receipts and independent review | Partial; whole behavior not established |
| Original image construction | Previous image-fidelity stage:76,800 bytes equal ID2966; private opaque original-byte carriers remain | Offline source image only |
| Original resident provider / startup | Numeric address witness and conditional reference entry/frame contracts | Missing physical resident implementation/ABI |
| Memory, interrupt and peripheral compatibility | Prior raw instruction/source contracts; physical mappings/frame producer unknown | Unproven |
| Actual TSL9 hardware identity | Candidate evidence; no PCB/chip marking verification | Unproven |
| Selected BOOT installed and update acceptance | ID2580 source shape fits75 pages; UID, root loader, metadata persistence unknown | Unproven |
| Complete original APK update flow | Original outer flow documented; sender reconstructed; SDK/timers/provider composition incomplete | Partial |
| BIN writable by original BLE OTA to original hardware | No live BLE, device acceptance or hardware build/run evidence | Not achieved |

The previous source-identical BIN remains `NOT-FLASH-VALIDATED`. This round does
not replace it with a claimed usable firmware. Next source-level work should
compose the selected BOOT numeric/live command adapter with the existing Flash,
metadata and callback boundary models, then reconstruct outer updater timer and
stop interactions. Physical gates need evidence from the actual hardware; they
cannot be satisfied by additional host tests or by copying a conditional ROM.
