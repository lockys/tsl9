# Preliminary independent source review

No blocking source finding was identified in this snapshot. This is not the final artifact/test receipt review or a sealed integration result. Source snapshot `src/ota_contract.c` SHA256 is `14b52a0afeee85e02ad507b657739e2fc3aefa0054a46dc1e368b9ab43030a9e`.

The sealed protocol report `9a66b861219b9d0b2307f5968bd5e44081e40ccb48600ca397713485145d0564` and checker `a09084d4b93a417ff431a9edfb47b4dfb4d59b2a295d02e065203bb2c5890443` were read. All original instruction rows in its three relevant contexts were independently reassembled and compared with fixed ID2966 SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`: handler9C4A..9E5C530B/169 instructions; page-response9B8E..9C0A124B/50 instructions; quarter worker9C0A..9C4A64B/23 instructions. The combined718 bytes are contiguous within each declared range, with no extra bytes or holes.

Manual source comparison:

- `ota_contract.c:39-57`: W active/length/page guards, original unsigned alias arithmetic, aligned-down source and conditional copy, four sequential delegated quarter calls, Flash load followed by live source load, first-known mismatch FF response, all-match page response.
- `ota_contract.c:25-37`: allocation1026, silent null allocation, original low-index-byte store before high byte, actual numeric Flash-source copy, TX with original connection/command and1026 bytes, then release through nominal40068. Release HALT/TRANSFER stops the represented caller; no original a0 return is invented.
- `ota_contract.c:63-80`: U clears active before UID; helper raw zero means match; low8(length-1) is preserved; S retains first mode for reply and re-reads live mode after UID before setting active. S failure replies `[255,1]`; success replies `[saved_mode,1]`.
- `ota_contract.c:81-95`: E and R require active and exact15/16 bytes; E requires mode0 and UID14 before active clear/scheduling; R checks UID before reading its page and deliberately has no W page27 limit.
- `ota_contract.c:6-24`: numeric requests and explicit backend; partial-known branch handling is conservative; HALT/TRANSFER prefixes remain distinct. Full32-bit command comparisons match the original branch tree.

`OC_PROGRAM256(target9C0A)` is a delegated primitive. Although the source map pins its64-byte body, this model does not implement the worker's CSR/status49/MMIO sequence; it preserves a real dependency rather than substituting197BE. `OC_SMALL_REPLY` uses an owned host payload view and does not claim the original stack pointer or C ABI. Hardware, resident behavior, IRQ, physical persistence and OTA readiness remain unproved.

The initial test sources were inspected, not executed or frozen here. Existing normal-operation prefix tests already cover release HALT/TRANSFER. Suggested strengthening before final freeze: mutate live source in the Flash READ32 provider immediately before9D16, rather than only after the fourth program call; exercise R page28/FFFF without importing W's bound; low8 UID length aliases and raw zero/nonzero/unknown; unknown active/GP/page bytes. These are test recommendations, not defects in the current source ordering.

Final six source pins, documents, final C/C++ host receipts/executables and a read-only replay are still required before final review/seal. No compiler, firmware, emulator, network or hardware was run by this preliminary source review.
