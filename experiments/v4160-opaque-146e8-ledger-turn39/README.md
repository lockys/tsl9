# 146e8 bounded static ledger

Offline decode of `[0x146e8, 0x14700)` against the full SHA-256 pinned reference image and source fragment. Records are independently specified literals; unsupported encodings fail closed. The final JAL targets `0xd4e0` and links `0x14700`. The ordered word load and store both address `(sp + 68) mod 2^32`. Callee behavior and effects beyond the window are not inferred. This is static decoding, not target execution or ISA simulation.

The CLI emits JSON with `passed: false` and returns 1 even when the bounded ledger succeeds; `bounded_passed` indicates only this limited check. All arguments are rejected, with the same failure contract. Full reference and source pins are checked before and in `finally` after analysis, including errors.

From this directory, run the indexed Python executable with `-B -m unittest -v`, then with `-B -O -m unittest -v`. No compiler or external decoder is used.
