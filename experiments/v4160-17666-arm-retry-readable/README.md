# 0x17666 — notify + arm periodic retry

Reconstruction of the original v4.1.60 function at image offset `0x17666..0x1769E` (entry `0x17666`
loads provider slot +88; `0x1766C` is the prologue).

## Behavior

```
provider+88(gp[379], 1, 2);   # notify with the stored id and (1, 2)
if (flag != 0) return;        # caller asked not to arm
if (gp[378] != 0) return;     # already armed (idempotent)
0x90B0(&0x176A0);             # arm the periodic retry handler
gp[378] = 1;                  # mark armed
```

This closes the loop with `0x176A0` (the periodic retry-register reconstructed in
`v4160-176a0-retry-register-readable`): the arm pointer is PC-relative (`auipc a0,0; addi a0,a0,26`
→ `0x17686 + 26 = 0x176A0`), and `gp[378]` is the single-shot "armed" guard so the retry is only
scheduled once.

## Verification

- `test.py` drives the real instructions from `0x17666` in `rv.py`, with provider `+88` and `0x90B0`
  as boundaries, over 20,000 iterations randomizing `flag`, the armed flag `gp[378]`, and the id byte
  `gp[379]`. It asserts the `provider+88(gp[379], 1, 2)` call, and — only when `flag == 0` **and**
  `gp[378] == 0` — the `0x90B0(0x176A0)` arm followed by `gp[378] = 1`; otherwise a plain return with
  `gp[378]` unchanged. The `0x90B0` argument equalling `0x176A0` validates the auipc pointer. All pass.

Offline static analysis only; no hardware was accessed.
