# 0x19B56 — subsystem init routine

Reconstruction of the original v4.1.60 function at image offset `0x19B56..0x19BD2`.

## Behavior

The init routine called by the handler-setup sequencer (`0x19B16`). It runs a fixed ordered
sequence of sub-calls with constant arguments, then builds a 4-word config descriptor on the stack
and passes it to provider `+116`:

```
0x19142(0x18000000, 1)
0x19076(1)
0x190C6(1)
0x1909E(0)
0x190DA(512)
0x190E6(1)
0x19272();  0x19272()
0x19248(1)            # register-pair write (reconstructed in v4160-19248-*)
0x19272()
0x19220(0)
0x19272()
0x197B8()             # -> 0x1929A(3)
descriptor = { fn = 0x191C6, 0xFFFFFFFF, 0x3E83E80, 0 }
provider+116(&descriptor)
```

The descriptor's first word is a PC-relative code pointer: `auipc a5,0xfffff; addi a5,a5,1548`
(auipc PC `0x19BBA + 0xFFFFF000 + 1548 = 0x191C6`). The four stack words are zeroed first, then
`[0]=0x191C6`, `[1]=-1`, `[2]=0x3E83E80`, `[3]` stays `0`.

## Verification

- `test.py` drives the real instructions from `0x19B56` in `rv.py`, with all 13 sub-calls and
  provider `+116` as boundaries. Since the routine takes no inputs and uses only constants, a single
  run is exhaustive. It asserts: the exact ordered call list with each explicitly-materialized
  argument; and the descriptor read back from the stack equals `[0x191C6, 0xFFFFFFFF, 0x3E83E80, 0]`,
  which validates the auipc/addi code-pointer computation. All pass.

Offline static analysis only; no hardware was accessed.
