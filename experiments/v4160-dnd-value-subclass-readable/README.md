# DND (免打擾) value sub-class update from connection — readable, named C

Readable/named reconstruction of the DND value-flag update inside the `0xA204` handler
(`0xA254..0xA298`), goal "完全可讀化".

## Behavior
```
sub = conn[9] & 3;                  // conn = *(void**)(gp+84); low 2 bits of link byte 9
value[gp+178] = { 0:0, 1:1, 2:unchanged, 3: provider_random_56() & 1 }[sub];
```
`provider_random_56()` is the provider-table slot +56 (0x40038). The updated `value` then
drives the pending-request selector ([v4160-dnd-request-select-readable](../v4160-dnd-request-select-readable)).

## Verification
`test.py` drives the real instructions in `rv.py` from `0xA254` with `conn[9]` and the prior
`[gp+178]` seeded and provider slot +56 stubbed; 30,000 random cases assert the resulting
`[gp+178]` for every sub-class (incl. sub==2 unchanged and sub==3 random-bit). All pass.
Compiles under `experiments/compile_check_readable.py`.

## Evidence note
TSL9-internal DND state derived from the connection link byte — not a decoded Tesla CAN-bus
signal (no TSL9-specific Tesla CAN spec available). Offline static analysis only.
