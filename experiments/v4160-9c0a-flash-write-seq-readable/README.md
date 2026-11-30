# 0x9C0A — flash/NVM write sequence

Reconstruction of the original v4.1.60 function at image offset `0x09C0A..0x09C48`. This is the
flash/NVM write helper the descriptor committers `0x12EE6` / `0x12F48` call to commit a 256-byte config
block to the `0x8077xxx` region.

## Behavior

```
csrc mstatus, 136;       // disable interrupts (atomic flash sequence)
0x18E98();               // begin
0x18E90(49);             // command 49
0x18EC4(addr);           // set address
0x18EF2(addr, buf);      // write data
0x18EB6();               // finish
csrs mstatus, 136;       // re-enable interrupts
```

It runs the flash-controller operation chain atomically under interrupt-disable: begin, issue command
`49`, set the target address, write the buffer, finish. The five sub-ops (`0x18E98`/`0x18E90`/`0x18EC4`/
`0x18EF2`/`0x18EB6`) are the same flash-controller primitives seen in the lifecycle wrapper `0x197BE`.

## Verification

- `test.py` drives the real instructions from `0x09C0A` in `rv.py` (with a CSR dict so the
  `csrc`/`csrs` interrupt-mask ops execute), with the five flash ops as boundaries, over 20,000
  iterations randomizing `addr` and `buf`. It asserts the exact ordered call list
  `[18e98, 18e90(49), 18ec4(addr), 18ef2(addr, buf), 18eb6]`. All pass.

Offline static analysis only; no hardware was accessed.
