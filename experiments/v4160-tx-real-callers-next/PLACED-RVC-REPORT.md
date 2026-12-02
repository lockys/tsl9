# Compressed TX callers: isolated placed-link diagnostics

`placed_rvc.py` tests each saved caller independently against each of four hash-pinned saved aggregates: candidate-aliases C and C++, and unplaced C and C++. Both normal and optimized Python runs passed all eight cases. These are real `ld.lld --no-undefined --no-relax` links using a synthetic fixed-position layout; temporary files are created outside the repository and removed.

| Saved caller section | Address | C.JAL PC | Complete linked caller and BIN bytes | Decoded target |
|---|---:|---:|---|---:|
| `.text.tsl9_filter_emit_8358` | `0x8358` | `0x8368` | `83c6240003552400500089069305000cfd25` | `0x8a56` |
| `.text.tsl9_callback_completion_block_840c` | `0x840c` | `0x841c` | `5a9903552900930624000a869305000c2d2d` | `0x8a56` |

Each saved caller has exactly one relocation, type 45 (`R_RISCV_RVC_JUMP`), at offset `0x10`, with zero addend and the expected TX symbol. In a temporary copy, the old TX definitions are made undefined, the caller and relocation are extracted and checked again, and the candidate TX and RAM objects are compiled. The linked and original BIN instructions are independently decoded as RV32 C.JAL. Decoder checks cover zero, negative, and boundary displacements and invalid lengths/opcodes.

The complete 18-byte caller and 280-byte TX section are compared to the original 76,800-byte BIN, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, using BIN offset = address minus `0x8000`. TX is placed at `0x8a56`; the section-backed RAM provider is checked and placed at `0x2000b18c`.

For every case, omitting TX and omitting RAM separately produced the expected linker undefined-symbol errors; no output ELF exists to validate for these failures. Moving the TX provider by `+2` and changing the saved caller relocation addend by `+2` each produced a successful link decoding to `0x8a58`; the same positive-case validator rejected each specifically for its decoded destination.

Reproduce:

```
python -B experiments/v4160-tx-real-callers-next/placed_rvc.py
python -OB experiments/v4160-tx-real-callers-next/placed_rvc.py
```

Review found that an earlier version emitted a success JSON object before the second caller was tested. It now emits one JSON result only after both callers succeed; both commands were rerun successfully.

This is evidence only for isolated saved caller edges in the synthetic layout. It is not an aggregate substitution, full image, device test, runtime observation, or flashability claim.
