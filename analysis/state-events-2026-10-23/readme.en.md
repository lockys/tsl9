# State packing and update notification

Added [C/C++ source](../../src/native/receive/state_events.c) for the complete original137C0–13CDC span:1308B/461i match in both language artifacts after original-VA relocation encoding. **Full physical hardware/OTA compatibility remains unproved; no new BIN or flashing.**

| Original entry | Confirmed static content |
|---|---|
|137C0|33-byte staging/getter bit packing; record checks lead to8A56 withA1=0xB0,A3=33|
|13B4C|Zero-return branch,copy-shaped call,8A56 and cleanup-shaped tail; real allocation/copy/release behavior depends on unknown providers|
|13BA6|Match two16-bit IDs and write the selected tag byte|
|13BD2|Record checks and original0→1index structure;8A56 receivesA1=0xD1,A3=8|
|13C4E|Original unsigned time-difference decision:immediate137C0 or its function address registered with existing9124|
|Existing81B0|Reuses actual complete26B C code;4007C indirect call followed bylow32(A0×10)>>4;units unknown|

These are instruction/call-argument observations,not successful transmission. S/SP/GP preservation across opaque calls is not assumed; no bounded-iteration claim. Slot-shaped reads after40070 use then-liveS1. Allocation/copy/cleanup labels are candidate associations only.

Genuine graph:7346B code+60B tables,676 FUNC/498 RELA/93 UND. Existing6038B+60B remain unchanged.68old unresolved−2resolved+27new getters=93. Complete curation:78C/H files,52native units,104comparisons/208objects; prior102results and613artifact records unchanged.191new architectural regions are not191user features.

Next priority: [complete original clock control flow](critical-clock-frontier.json). Original234B/93i differ from the existing232B diagnostic and include a reachable post-RET store/backward jump. This is code/layout evidence,not proof of hardware failure. Full original startup proof remains required. [27getter dependencies](next-providers.json) remain recorded;96B/first-RET reads are triage only.

[Full summary/completion gates](summary.json) · [Receipt provenance](publication-provenance.json) · [Replay](../../experiments/tsl9-state-events/readme.en.md)

Feature candidates: passive routing/status and deferred-update diagnostics. Ideas only; no device feature or live data logging added. Raw receipts remain local; derivatives replace paths only. Existing history privacy findings remain unresolved,so no commit/push. Work started2026-10-23 and continued validation on2026-10-24.

[繁體中文](README.md)
