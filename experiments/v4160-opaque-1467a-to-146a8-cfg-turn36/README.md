# 0x1467a–0x146ac bounded static CFG

Run with the indexed Python interpreter:

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe experiments/v4160-opaque-1467a-to-146a8-cfg-turn36/probe.py
```

Also run with `-O`. No arguments are supported. Every invocation returns global `passed: false` and exit 1; `bounded_passed: true` reports only local success, not global verification. The program pins the entire fixed decoded BIN and the entire source fragment by SHA-256, independently attempts to read both before and after analysis even on failure, and requires identical bytes and pins. Failures are sanitized and publish no partial evidence. BIN load base is 0x8000. It statically decodes only the 50 bytes in [0x1467a, 0x146ac); JSON lists every PC, little-endian raw encoding and register numbers/immediates. The whitelist and exact expected list prevent unrecognized or hidden transfers. This is not execution, emulation, a proof of branch feasibility, or a source/binary equivalence claim.

At 0x14682, raw `639ae600` decodes as `bne x13,x14,+20`, PC-relative to 0x14696, with fallthrough 0x14686. The fallthrough sequence reaches 0x14696 without another transfer, joining the taken edge. The common sequence reaches the first call at 0x146a8, `jal x1,-29118` to 0xd4ea. The analysis ends at the call; it does not infer callee behavior or incoming edges. RV32C instruction boundaries are assumed from the stated entry point.

The probe flips every bit of the actual 50-byte window (400 cases), requiring the exact encoding guard to reject each; it also rejects synthetic wrong-branch and wrong-join/transfer lists and checks a negative branch immediate at a separate PC. No `assert` is used, so optimized mode retains checks. No compiler, target, hardware, or existing source files are changed or invoked.
