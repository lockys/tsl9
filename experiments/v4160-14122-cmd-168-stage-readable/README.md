# 0x14056 — cmd==168 stage at 0x14122 (readable slice 3)

Third readable-C slice of the 1008-instruction dispatcher `0x14056`. Reached from the entry
classifier when `cmd == 168`.

## Behavior

```
if (a3 != 4) return;                       // length field must be 4
konst = {0x41,0x61,0x42,0x62};             // bytes of 0x62426141 (little-endian)
conn  = *(uint8_t**)(gp+84);
rec   = s0;                                 // the saved a2 record
for (i = 0..3)
    if (rec[i] != conn[12+i] && rec[i] != konst[i]) {
        notify_13f66(a0, 168, 0);           // field byte matched neither -> negative notify
        return;
    }
accept_13e0e(a0, 1);
accept_13dd4(0);
```

Each of the four record bytes must equal either the live connection byte `conn[12+i]` or the
corresponding constant byte; all four matching invokes the two accept handlers, otherwise a
single negative notify is emitted. (Structural description only — no usage or bypass guidance.)

## Verification

- `test.py` drives the real instructions in `rv.py` from `0x14056` (entry prologue + this
  stage execute), with `0x13F66`/`0x13E0E`/`0x13DD4` as boundaries. 60,000 cases over random
  `a0`, `a3` (biased to 4), and record/connection bytes (biased to hit matches) assert: the
  `a3 != 4` early return; the exact call (single `notify_13f66(a0,168,0)` on first non-match, or
  `accept_13e0e(a0,1)` then `accept_13dd4(0)` on all-match); and the call arguments. All pass.

Offline static analysis only; no hardware was accessed.
