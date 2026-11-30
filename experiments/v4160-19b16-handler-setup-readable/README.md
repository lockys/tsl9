# 0x19B16 — flag-dispatcher handler setup

Reconstruction of the original v4.1.60 function at image offset `0x19B16..0x19B54`.

## Behavior

A short setup sequencer that wires the flag-field dispatcher (`0x1995C`) into the system:

1. `prov128(&0x1995C)` — register the dispatcher as a handler; store the returned id as a byte in
   `gp[388]`. The handler pointer is built with a PC-relative `auipc a0,0; addi a0,a0,-458`
   (auipc PC `0x19B26 − 458 = 0x1995C`), confirming it points at the dispatcher reconstructed in
   `v4160-1995c-flag-dispatch-readable`.
2. `init_19b56()` — run the subsystem init routine at `0x19B56`.
3. tail-call `prov88(gp[388], 0x2000, 0x2EE00)` — the same provider-+88 call shape the dispatcher's
   bit-13 branch uses, now with the freshly-registered id.

## Verification

- `test.py` drives the real instructions from `0x19B16` in `rv.py`, with provider `+128`/`+88` and
  `0x19B56` as boundaries, over 20,000 randomized handler-id return values. It asserts the ordered
  events `[p128(0x1995C), init(), p88(id & 0xff, 0x2000, 0x2EE00)]`. The `p128` argument equalling
  `0x1995C` validates the auipc/addi code-pointer computation. All pass.
- `0x19B56` (the larger init routine) is treated as a boundary here and will be reconstructed
  separately.

Offline static analysis only; no hardware was accessed.
