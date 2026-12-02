# Additional saved TX callers: isolated placed-link diagnostics

`placed_more.py` builds on `placed_one.py`. Normal and optimized Python (`-B` and `-OB`) both passed for all four pinned saved aggregates: candidate-aliases C and C++, and unplaced C and C++. Each caller is linked separately with `--no-undefined --no-relax`. Temporary build artifacts are created outside the repository and removed.

| Saved section | Address | JAL PC | Whole linked caller / original BIN bytes | Decoded linked and original target |
|---|---:|---:|---|---:|
| `.text.tsl9_events_13b78` | `0x13b78` | `0x13b80` | `a2464a852286ce85ef407fed` | `0x8a56` |
| `.text.tsl9_events_13c2a` | `0x13c2a` | `0x13c2e` | `9305100def409fe2` | `0x8a56` |

The original 76,800-byte BIN is SHA-256 pinned to `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The comparison assumes BIN offset = address minus `0x8000`. The projected saved caller retains its sole `R_RISCV_JAL` relocation with zero addend, while the saved TX definitions are made undefined in a temporary copy. The candidate TX section is placed at `0x8a56` and compared with the BIN, and its RAM provider is placed at `0x2000b18c`.

For each caller and aggregate, omitting TX or RAM caused an actual linker undefined-symbol failure. Moving TX to `0x8a58` and changing the caller relocation addend to `+2` each linked to `0x8a58` and were rejected by the same destination validator used for the positive case.

Reproduce with the indexed Python interpreter:

```
python -B experiments/v4160-tx-real-callers-next/placed_more.py
python -OB experiments/v4160-tx-real-callers-next/placed_more.py
```

These are synthetic fixed-position diagnostic links of isolated saved caller sections, not fresh aggregate substitution or a full firmware image. They do not establish actual firmware integration, runtime behavior, or flashability.
