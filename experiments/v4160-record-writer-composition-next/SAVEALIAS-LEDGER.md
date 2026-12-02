# SAVEALIAS synthetic event ledger

This is the manually derived event sequence for the SAVEALIAS case, transcribed from the separate review of the existing instruction descriptions and case inputs. `R` and `W` denote accesses, width is in bytes, and values are zero-extended. It was cross-checked against the existing bounded projections, which are not an independent CPU implementation. The table makes that comparison auditable; it does not establish physical MMIO behavior, actual reachability, fault behavior, or device execution.

Assumptions include initial `sp=0x40006588`, synthetic status `0x04000000`, sparse zero-filled little-endian RAM, successful accesses, no asynchronous interference, and the modeled provider returning normally without memory events while preserving the registers needed by the continuation. Post-prologue `sp=0x40006558`. Saved `s0` and `ra` alias the bank-0 writer words at `0x40006580` and `0x40006584` respectively.

```text
 #  op address    width value
 0  W  40006580   4     11223344
 1  W  40006584   4     55667789
 2  R  000030a7   1     00000001
 3  R  00003054   4     00005000
 4  R  00005004   1     00000000
 5  R  000030c1   1     00000002
 6  R  0000200b   1     00000000
 7  R  00002000   2     00001234
 8  R  00002002   1     00000056
 9  W  4000656c   2     00000000
10  W  40006564   4     00001234
11  W  4000656e   1     00000056
12  R  0004004c   4     12345679
13  R  40006408   4     04000000
14  R  40006580   4     11223344
15  W  40006580   4     00000000
16  R  4000656c   1     00000000
17  R  4000656d   1     00000000
18  R  40006564   4     00001234
19  R  40006580   4     00000000
20  W  40006580   4     46800000
21  R  4000656e   1     00000056
22  W  4000656e   1     00000006
23  R  40006584   4     55667789
24  W  40006584   4     55667780
25  R  40006584   4     55667780
26  W  40006584   4     55667786
27  R  40006570   1     00000000
28  R  4000656f   1     00000000
29  R  40006571   1     00000000
30  R  40006572   1     00000000
31  W  40006588   4     00000000
32  R  40006574   1     00000000
33  R  40006573   1     00000000
34  R  40006575   1     00000000
35  R  40006576   1     00000000
36  W  4000658c   4     00000000
37  R  40006580   4     46800000
38  W  40006580   4     46800001
39  R  40006584   4     55667786
40  R  40006580   4     46800001
```

`test_savealias_ledger.py` checks this transcription against the existing fixture and replays the ordered reads and writes against separately seeded synthetic byte memory; the status read at event 13 is injected. The replay checks memory consistency, not instruction semantics or independently executed firmware.

Events 0–12 cover the dispatcher entry and synthetic provider lookup; 13–38 cover the writer. The writer masks the first saved word, packs `(0x1234 << 21) & 0xffffffff` into it, and later sets bit zero. It clears the low nibble of the second saved word and inserts `0x56 & 0xf`. Events 39–40 restore the changed `ra` and `s0` in that order. The modeled return target is `ra & ~1 = 0x55667786`.

Derivation references: `experiments/v4160-record-dispatch-entry-next/README-next-12a14.md`, `experiments/v4160-record-dispatch-entry-next/README-predicate-821e.md`, `experiments/v4160-record-dispatch-entry-next/README-after-821e.md`, `experiments/v4160-peripheral-bank-next/next_notes.md`, `experiments/v4160-peripheral-bank-next/branch_notes.md`, `experiments/v4160-peripheral-bank-next/pack_notes.md`, and `experiments/v4160-peripheral-bank-next/tail_notes.md`. These sources and the projections may share errors. The source image is 76,800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.
