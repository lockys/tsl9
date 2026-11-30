# 0x937E — device-id signature validation

Reconstruction of the original v4.1.60 function at image offset `0x937E..0x93A8`. It validates the
device-id signature: it fetches the stored id word via `0x9E84`, computes the device-id signature via
`0x9334`, compares the computed signature against the stored checksum (the high 16 bits of the
fetched word), and records the 1/0 validity flag in `gp[167]` (read back by the getter `0x81AA`).

This closes the device-auth chain: `0x92BA` (build id) → `0x9334` (signature) → `0x937E` (validate,
writes `gp[167]`) → `0x81AA` (read flag).

## Behavior

```
(stored_word, _) = fetch_9e84();
stored_checksum = (stored_word >> 16) & 0xFFFF;
sig = devid_signature_9334();
gp[167] = (stored_checksum == sig) ? 1 : 0;
```

## Verification

- `test.py` drives the real instructions from `0x937E` in `rv.py` over 15,000 iterations. `0x9E84` is
  a stop (its returned word is injected); the provider `+76` copy used by the embedded `0x92BA` is
  performed in the harness; the real `0x9334`/`0x9290` run natively. For random factory bytes the
  expected signature is computed independently, and the stored checksum is set to match (50%) or
  differ; the harness asserts `gp[167]` equals `(stored == sig) ? 1 : 0`. All pass.

Offline static analysis only; no hardware was accessed.
