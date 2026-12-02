# v4.1.60 callback-table entry 0x90b0

Offline, bounded reconstruction of `0x90b0..0x90cb`, pinned to BIN SHA-256
`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.
The existing `src/native/receive/callback_table.c` remains unchanged. The host C
projection is not a firmware-ABI implementation.

With entry stack pointer S, the instructions write `s0` to S-8, `s1` to S-12,
and `ra` to S-4, in that order. They then read the word at `0x2000be0c`
(record base `0x2000be08` plus 4) and compare it to `a0`: equality falls
through to `0x90cc`; inequality branches to `0x9110`. The model stops there;
it does not establish what either branch does. Other untracked registers,
faults, interrupts, concurrent changes and actual memory mapping are outside
its scope.

On synthetic shared RAM, S values `0x2000be14`, `0x2000be18`, and `0x2000be10`
make the saved `s0`, `s1`, or `ra` respectively replace that first loaded word.
An example connects the pinned `0x1061c` projection to this entry: if
`0x1070a` entered at `sp=0x2000be24`, intervening calls preserve stack state,
`0x1061c` reaches this entry with S=`0x2000be14`, and inherited `s0=0x1061c`,
the stack store makes the comparison equal. This is a conditional witness,
not proof of device reachability, normal provider returns, or behavior after
`0x90cc`. Some wider tests use unaligned addresses and model successful
little-endian accesses; they do not establish hardware support for these.

`scan.c` and `test_scan.py` continue after the first mismatch: index and
record pointer advance through 15 records of 12 bytes, stopping at the first
matching word or restoring the saved registers and returning 1 if none match.
The test decodes the pinned `0x9110..0x9123` instruction window and models the
already-pinned `0x90c6` load/branch as one step. It covers all 15 match positions,
absence, duplicate keys, ordered frame reads, a synthetic stack/table alias,
and stride, termination and restore-order mutants. This is still a bounded
shared-memory projection; it stops before the matched-record handling at
`0x90cc` and does not establish that the table or stack are accessible on-device.

C11/C++17 host builds and a bounded original-instruction decoder are compared,
including shared-memory and wrap cases. Mutant C table address, store order and
branch condition are detected. BIN-byte mutations test identity, not the
semantic sensitivity of every instruction.

```
python experiments/v4160-callback-table-90b0/test_entry.py
python -O experiments/v4160-callback-table-90b0/test_entry.py
python experiments/v4160-callback-table-90b0/test_scan.py
python -O experiments/v4160-callback-table-90b0/test_scan.py
```

The compiler environment may emit a `vswhere.exe` missing warning even when
builds succeed. The tests reuse the earlier wrapper compiler/BIN helpers.
