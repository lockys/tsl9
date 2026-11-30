# 0x10630 — rotating table-driven packet send

Reconstruction of the original v4.1.60 function at image offset `0x10630..0x1069C`.

## Behavior

Builds a 12-byte packet on the stack from a lookup table, indexes it with a rotating counter, sends it,
and advances the counter:

```
idx = gp[328];
row = ([0x2000BFB8] != 0) ? 17 : 0;        // pick a table row (second row when the flag is set)
pkt[0:2] = 540 (0x021C);                    // fixed header
pkt[2]   = 8;
pkt[3]   = table[row];                      // row's first byte (count/kind)
pkt[4:9] = 0;
pkt[9]   = (idx << 4) & 0xFF;
pkt[10]  = table[row + idx + 1];            // the idx-th entry of the selected row
pkt[11]  = 0;
0x12A08(&pkt);                              // send
gp[328]  = (idx + 1) & 15;                  // rotate 0..15
```

The table is firmware data at `0x1A4F4` (two 17-byte rows); the selector is the flag byte
`[0x2000BFB8]` that `0x1061C` clears, so the two rows correspond to two operating states. Successive
calls walk the 16 entries of the selected row, emitting one per call with its index packed into
`pkt[9]`.

## Verification

- `test.py` drives the real instructions from `0x10630` in `rv.py`, with `0x12A08` as a boundary and
  the 34-byte table preloaded with controlled random values, over 20,000 iterations randomizing the
  selector flag, the rotating index `gp[328]` (0..15), and the whole table. It asserts the assembled
  packet bytes (`[1C, 02, 08, table[row], 0,0,0,0, 0, idx<<4, table[row+idx+1], 0]`), the `0x12A08`
  call with the correct buffer, and the `gp[328] = (idx+1)&15` rotation. All pass. (The verification
  covers the row/index logic over arbitrary table contents; the live table is firmware data.)

Offline static analysis only; no hardware was accessed.
