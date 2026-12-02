# TX exact-profile compiler feasibility

Offline isolated experiment, not a production integration. Real Android NDK clang 18.0.2 and ld.lld compiled the existing fixed-PC reconstruction in a temporary directory. The prior profile is reproduced from `experiments/v4160-tx-selected-overlay-next/verify.py`; the exact common profile and language flag order are reproduced from `src/native/tx_candidate/verify.py`. The common flag list is checked for drift against the latter's AST without importing or running it. The language-specific options are transcribed separately. No compiler output is retained.

## Result

For both C11 and C++17 the exact-profile compilation **succeeded** with `-Werror`; this is not a fixed-register compilation failure. Compared with a fresh compilation under the prior overlay profile, each ET_REL `.text.tx` is 280 bytes and identical byte-for-byte. Its TX-owned symbol projection (name, value, size, info, visibility, owner) is identical: `$x.0` (0, 0), `tx_study` (0, 280), `tsl9_filter_external_8a56` (0, 0), `__tsl9v4160_call_8a56` (0, 8), `tsl9_tx_oversized_return` (278, 2). The global function symbols have info 18 and other 0; `$x.0` has info and other 0. All relocations in each object are compared; there are **none**. File and unrelated section symbols are not included in the symbol projection.

Each exact-profile object was actually linked independently with `.tx_replacement` at `0x8a56` using `--no-undefined --no-relax`. The linked 280 bytes match the original BIN slice `[0x8a56-0x8000, 0x8b6e-0x8000)` exactly; section SHA-256 `3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b`. The BIN is checked for length 76800 and SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` before use.

Negative controls operate on the actual linked section: flip a linked byte and require the byte-comparison failure, require the actual section at an incorrect address and check its precise placement failure, and decode the actual AUIPC/ADDI pair with PC shifted by two and require the specific RAM-address failure. They do not simulate a different linked image. Separate tests verify that controls reject both a wrong failure reason and unexpected success.

## Reproduction

Supply the directory containing the real clang and ld.lld as `TOOL_DIR`; the directory is intentionally not recorded here. Run from the repository root:

```
python -I -B experiments/v4160-tx-exact-profile-next/verify.py --tool-dir TOOL_DIR
python -I -OB experiments/v4160-tx-exact-profile-next/verify.py --tool-dir TOOL_DIR
python -I -B experiments/v4160-tx-exact-profile-next/test_verify.py
python -I -OB experiments/v4160-tx-exact-profile-next/test_verify.py
```

All four commands passed. `-O` here tests Python guard behavior, not an alternate compiler profile; compiler flags retain `-Oz` in both runs. Successful JSON output contains no absolute paths; compiler failure diagnostics are suppressed to avoid publishing temporary paths.

## Limits

This is naked inline assembly reconstructed for a fixed PC, not a portable C implementation. The AUIPC/ADDI at `0x8ad6` computes `0x2000b18c` only at its fixed placement; it is a non-symbolic RAM dependency with no relocation. The link is isolated, not the prior full selected-overlay link or a production build; it does not establish external reference resolution, runtime behavior, ABI compatibility, full firmware equivalence, provenance, or flashability. No production integration or device operation was attempted.
