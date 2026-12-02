# Dispatcher handoff, bounded offline check

`test_handoff.py` joins the two existing handwritten, pinned-image decoders on synthetic registers and a synthetic byte read. For `s2 > 1`, byte 2 reaches `0x14c50`, byte 3 reaches `0x14ba8`, and bytes 4–255 reach `0x14098`; bytes 0 and 1 exit the first slice. Values 2 and 3 therefore must not be excluded from the handoff. For `s2 <= 1`, the first slice exits without reading. The test is not an independent CPU or evidence of actual reachability.

The `0x14ba8` boundary is **before** a JAL, not a byte load: pinned image bytes there start `ef 20 b0 7e`; the `lbu` bytes `83 47 14 00` start at `0x14bac`. `test_call_boundary.py` decodes the call target `0x17b92` and link register value `0x14bac`; selected synthetic mutations and a backward-offset vector are checked. The original and mutated instructions were cross-checked with `rasm2 -s`. The callee is not executed: a return to `0x14bac` is an assumption, and its registers and memory need not retain their pre-call values. Do not infer hardware behavior from this check.

`test_mutation_vectors.py` passes three selected synthetic mutations to the second handwritten decoder after pinning the unmodified image. Branch-offset, compare-register, and signed-displacement mutations produce specific different targets. Their encodings were also checked with `rasm2 -s`; these vectors are not modified firmware or exhaustive decoder validation.

Run from the repository root with `python -B experiments/v4160-dispatch-14b8c-handoff-next/test_handoff.py` and repeat with `-O -B`. The test imports local experiments and requires the original pinned BIN; it does not modify the BIN or call a device.
