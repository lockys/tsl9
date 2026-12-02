# State updates and record transfer

Added [C/C++ source](../../src/native/receive/state_access.c) and genuinely linked it into the existing graph. **Not flashable firmware; no physical hardware test.**

| Confirmed static evidence | Result |
|---|---|
| Original spans82A8–82D2,10032–10158 | All336B/108i match after original-VA control relocation encoding in actual C11/C++17 artifacts |
| Record access82A8 | 12-byte indexing and opposite argument directions; fresh4004C ROM tail, installed provider unknown |
| Updates10044/10096/100D6/10100 | Unsigned divide100, signed14/11-bit extension, bit0 mask; store/tail13C4E only on change |
| Indexed getter10130 | FreshGP+357 values7/8 return0; bounds unproved |
| Genuine partial link | 6038B code+60B tables;7 old names bind true definitions,new13C4E remains open; UND74→68 |
| Complete curation | 77C/H files,51native units,102comparisons/204objects; prior100results and601artifact records unchanged |

FUNC485 includes a zero-size alias at the existing24B C9B36 provider's address, not another implementation. Version1 incorrectly expected alias size24; its artifacts remain retained. Version2 explicitly checks the zero-size alias and the real provider's section,address,extent and complete original bytes.

WCH SDK names for40048/4004C are candidate associations only; no SDK provider was substituted into the device. Field meanings,time units,resident ABI,startup/memory/IRQ and physical hardware/OTA remain unproved. No new BIN or hardware access; earlier stopped tests were not retried.

[Full summary/completion gates](summary.json) · [Next13C4E frontier](next-frontier.json) · [Receipt provenance](publication-provenance.json) · [Replay](../../experiments/tsl9-state-access/readme.en.md)

Feature candidates: passive configuration snapshot/diff diagnostics and deferred-update diagnostics. Ideas only, not implemented in firmware. Original receipts remain local; derivatives replace paths only. Known history privacy findings remain unresolved; nothing was pushed.

[繁體中文](README.md)
