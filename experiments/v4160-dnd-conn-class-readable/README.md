# DND (免打擾) branch-class update from connection — readable, named C

Readable/named reconstruction of the DND branch classifier update inside the `0xA204` handler
(`0xA234..0xA294`), goal "完全可讀化".

## Behavior
```
cls = conn[4] >> 6;                 // conn = *(void**)(gp+84); top 2 bits of link byte 4
branch[gp+180] = { 0:0, 1:1, 2:toggle, 3:3 }[cls];   // toggle = (branch==0)?1:0
```
The updated `branch` then drives the pending-request selector
([v4160-dnd-request-select-readable](../v4160-dnd-request-select-readable)).

## Verification
`test.py` drives the real instructions in `rv.py` from `0xA234` with `conn[4]` and the prior
`[gp+180]` seeded, stopping at the `0xA254` join; 20,000 random cases assert the resulting
`[gp+180]` for every class (incl. the cls==2 toggle). All pass. Compiles under
`experiments/compile_check_readable.py`.

## Evidence note
TSL9-internal DND state derived from the connection link byte — not a decoded Tesla CAN-bus
signal (no TSL9-specific Tesla CAN spec available). Offline static analysis only.
