# 0x12AD0 — opcode dispatcher (canned responses)

Reconstruction of the original v4.1.60 function at image offset `0x12AD0..0x12B22`.

## Behavior

```
op == 0: 0x1299E();                                       // opcode-0 handler
op == 1: 0x19BF0(buf, &0x19D08, 94);  0x128FE(buf, 94);   // copy the 94-byte canned response, send
op == 2: 0x19BF0(buf, &0x19D68, 106); 0x128FE(buf, 106);  // copy the 106-byte canned response, send
else   : (nothing)
```

For opcodes 1 and 2 it copies a fixed response blob (94 bytes from `0x19D08`, 106 bytes from `0x19D68`)
into a local buffer via `0x19BF0` and sends it via `0x128FE`; opcode 0 invokes `0x1299E`; any other
opcode is a no-op. The response source addresses are PC-relative
(`auipc 0x12AEE + 538 = 0x19D08`, `auipc 0x12B0C + 604 = 0x19D68`).

## Verification

- `test.py` drives the real instructions from `0x12AD0` in `rv.py`, with `0x1299E`/`0x19BF0`/`0x128FE`
  as boundaries, over opcodes `0..3` plus 200 random out-of-range values. It asserts the per-opcode
  event list: `0x1299E()` for op 0; the `0x19BF0(buf, src, len)` copy and `0x128FE(buf, len)` send for
  ops 1/2 (with the correct source address and length); and no events otherwise. The source addresses
  equalling `0x19D08`/`0x19D68` validate the auipc computations. All pass.

Offline static analysis only; no hardware was accessed.
