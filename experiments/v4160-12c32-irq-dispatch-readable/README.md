# 0x12C32 — interrupt packet-dispatch handler

Reconstruction of the original v4.1.60 function at image offset `0x12C32..0x12C50`. It ends with
`mret`, so it is a machine-mode trap/interrupt handler.

## Behavior

```
0x18D78(0, &buf);                             // read the incoming packet into a local buffer
0x12BC8(buf.half[0], &buf[11], buf[10], 0);   // dispatch: command, payload pointer, length, 0
mret;                                         // return from interrupt
```

On the interrupt, it reads a packet (`0x18D78`), then dispatches it (`0x12BC8`) with the 16-bit
command/opcode (`buf[0..1]`), a pointer to the payload (`&buf[11]`), and the payload length
(`buf[10]`). This is the command-dispatch entry for the device's incoming BLE packets at interrupt
time.

## Verification

- `test.py` drives the real instructions from `0x12C32` in `rv.py`, with `0x18D78` (emulated to inject
  a controlled 24-byte frame) and `0x12BC8` as boundaries, over 20,000 iterations with fully-random
  frames. It asserts the ordered events `[18d78(0, &buf), 12bc8(buf.half[0], &buf[11], buf[10], 0)]`
  with the command, payload-pointer, and length extracted from the injected frame. All pass.

Offline static analysis only; no hardware was accessed.
