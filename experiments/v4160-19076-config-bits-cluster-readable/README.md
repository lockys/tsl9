# 0x19076 / 0x1909E / 0x190C6 / 0x190DA / 0x190E6 — config-register bit helpers

Reconstruction of five small routines (image offsets `0x19076`, `0x1909E`, `0x190C6`, `0x190DA`,
`0x190E6`) that set or clear fields in the config registers of peripherals at MMIO `0x40007000`
and `0x40021000`. All five are called by the subsystem-init routine `0x19B56`
(`v4160-19b56-subsystem-init-readable`).

## Behavior

| Fn | Register | Effect |
|----|----------|--------|
| `0x19076` | `[0x40007000]` word | bit 8 (`0x100`) = `flag ? set : clear` |
| `0x1909E` | `[0x40021020]` byte | `= (sel==1)?1 : (sel==4)?5 : 0` (written as a byte; cleared to 0 first) |
| `0x190C6` | `[0x40021024]` word | bit 0 (`0x1`) = `flag ? set : clear` |
| `0x190DA` | `[0x40021020]` word | `|= bits` (OR a 32-bit mask in) |
| `0x190E6` | `[0x40021020]` word | bit 15 (`0x8000`) = `(a0 != 0) ? set : clear` |

`0x190E6` splits into the set path (`lui a3,0x8; or`) and the clear path at `0x190F6`
(`lui a4,0xffff8; addi -1; and` → mask `0xFFFF7FFF`).

## Verification

- `test.py` drives the real instructions for each routine in `rv.py` (no boundaries — pure MMIO),
  over 20,000 iterations. For each it preloads the target register with a random value, runs the
  routine with a random argument, and asserts the resulting register matches an independent model
  (bit set/clear with all other bits preserved; the `0x1909E` selector map; the `0x190DA` OR). All pass.

Offline static analysis only; no hardware was accessed.
