# 0x9334 — device-id signature

Reconstruction of the original v4.1.60 function at image offset `0x9334..0x937C`. It computes a
16-bit signature over the device id: it assembles the 14-byte factory device id (`0x92BA`) and folds
its first **12** bytes through three CRC-16/CCITT (`0x9290`) steps per byte, mixing in a running
byte-sum. The validator `0x937E` compares this signature against a stored checksum and records the
result in `gp[167]` (returned by the getter `0x81AA`).

## Behavior

```
crc = 0x5AA5; sum = 0;
for (i = 0; i < 12; i++) {
    b = id[i];
    sum = (sum + b) & 0xFF;
    crc = crc16(crc, b);
    crc = crc16(crc, sum);
    crc = crc16(crc, crc & 0xFF);
}
return crc;                 // crc16 = CRC-16/CCITT, poly 0x1021
```

## Verification

- `test.py` drives the real instructions from `0x9334` in `rv.py` over 20,000 iterations. The
  provider `+76` copy (used by the embedded `0x92BA`) is performed in the harness so the id buffer is
  filled; the real `0x9290` runs natively. For random factory-page bytes, the returned signature is
  compared against an independent model (built on the already-verified CRC-16/CCITT). All pass.

Offline static analysis only; no hardware was accessed.
