# 0xA476 / 0xA4CC / 0xA4D8 — code classifier + wrappers

Reconstruction of a code classifier that routes to one of two downstream entries based on the
current operating-mode byte `[gp+357]`, plus two thin wrappers that supply the code and flag.

## Behavior

**`0xA476(code, flag)`**
```
if (((code - 1) & 0xFF) > 1) return;             // code must be 1 or 2
mode = [gp+357];
in_set = (mode <= 10) && ((1630 >> mode) & 1);   // mask 0x65E -> modes {1,2,3,4,6,8,9}
if (!in_set) {
    pick = flag ? (code == 1) : (code == 2);
    tail B6F4(6 + pick);                          // 6 or 7
} else if (flag) {
    tail CD58((code == 2) ? 6 : 2, 4);
} else {
    tail CD58((code == 2) ? 4 : 8, 4);
}
```

- **`0xA4CC()`** — `tail A476([0x2000BED3], 0);`
- **`0xA4D8()`** — `[0x2000BED4] = 1; tail A476([0x2000BED3], 1);`

`0xB6F4` command latch, `0xCD58` notify-state entry.

## Verification

- `test.py` drives the real instructions in `rv.py` (139,072 cases):
  - `0xA476` — **exhaustive** over all `code` (0..255) x `flag` (0,1) x `mode` (0..255);
    a Python reference model asserts the early return, the `B6F4` tail arg, and the `CD58`
    tail args for every combination;
  - `0xA4CC` (4,000) and `0xA4D8` (4,000) — random code/mode; assert the wrapper routes to
    `0xA476` with the right flag and, for `0xA4D8`, that `[0x2000BED4]` is set to 1.
  - All pass.

Offline static analysis only; no hardware was accessed.
