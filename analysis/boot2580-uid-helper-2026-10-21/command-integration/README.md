# BC command → complete UID helper host composition

Both C11 and C++17 independently compile and link the actual `boot_command.c`, new `uid_helper.c` and this scope's `test-composition.c`. Each language passes13 groups /2,226 assertions. The positive provider delegates BC_IDENTITY to `ub_identity_bridge`; it does not substitute a comparison scalar. No parent source or prior sealed scope is modified.

The shared synthetic RAM receives the comparator and builder's actual modeled frame stores/loads, and a synthetic12-byte source window provides the original8+6 byte copy requests. Copy1 sees a synthetic raw target6001; its provider changes the slot so copy2 must freshly observe7001. Each provider returns an unrelated DEADBEEF scalar. The local helper's14-byte comparison, rather than that scalar, supplies raw0 or raw1. No physical UID bytes, device memory or serialized control packet are used.

The13 groups cover S raw0→freshmode→active/cancel/metadata/reply; U raw0 after activeclear; original low8 length271 behavior; U mismatch; provider-driven mode and saved-payload changes; bad helperlength with no helper frames/copies; unknown source bits; tail-copy HALT/TRANSFER after three bytes; wrong builder savedRA before comparison; wrong command savedRA after comparison; and unknown slot requiring an explicit provider. Input byte reads must precede expected byte reads. S metadata's unknown returned scalar is ignored, while nonreturn retains its prefix.

The second copy is an actual modeled tail request with comparator SP=B-32 and continuation1C94. HALT/TRANSFER after three tail bytes retains the first eight and three new bytes, propagates that SP to BC, and performs no comparison or reply. A halted command does not silently resume. Mutating the builder's savedRA produces a transfer before comparison; mutating the command's savedRA produces a transfer after the comparison, without entering S's mode branch. This is host contract behavior, not evidence that the original resident preserves registers or returns that way.

Two additional actual compiled countercases replace the positive BC_IDENTITY delegation with an unconditional raw0 scalar stub. Both languages compile successfully but exit1 at the full-helper state gate. They cannot claim success merely by reporting raw0. Their mutant sources, executables and rejection logs are sealed alongside the positive receipts.

`review.json` binds the source hashes, exact receipt paths and the sealed original `identity-link` proof. The checker rehashes all shared sources, native host test artifacts, logs, fixtures and both scope seals. It does not execute any binary during read-only replay:

```powershell
python -X utf8 -B apk-analysis/tsl9-boot2580-uid-helper-2026-10-21/command-integration/check-composition.py --check
```

Fresh host test commands are `verify.ps1`, `verify.ps1 -Cpp`, `verify.ps1 -ScalarStub` and `verify.ps1 -Cpp -ScalarStub` in this directory. They create new build directories and are distinct from replaying the sealed snapshot. The minimal link set needs no other contract-model source.

Limits remain explicit: pure-copy providers, declared return continuations and synthetic memory are assumptions; original ROM ABI, physical identity reads, device-info delivery, BLE, Flash, target startup and OTA readiness are not established. Neither original nor rebuilt target code is executed/emulated. No real UID, packet, network or hardware operation is performed.
