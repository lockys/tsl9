# 0x105c4 aggregate insertion: stock baseline only

A fresh unmodified baseline was built offline using
`scripts/verify-source-aggregate.py --compact-map`. No candidate leaf was
inserted. The output is unplaced, unresolved, non-flashable and is not proof
of original coordinate layout or relocation semantics.

For both C and C++, the verifier reported 140 fresh objects, 72 candidate
aliases and seven remaining undefined symbols. SHA-256 of this local run's
four aggregate objects:

| Output | SHA-256 |
| --- | --- |
| NOT-FLASHABLE-unplaced-c.o | 9583c6d3ce2e51117900db6bdf081add49e8d65c59e127933a70ad2c719013e8 |
| NOT-FLASHABLE-unplaced-cpp.o | 4cb54d0def34bb20c767b7c9db75c92fc49cf40e859e196163a54c8776be1c77 |
| NOT-FLASHABLE-candidate-aliases-c.o | 453c4af6fdd4956a7d3b0b982592881989649825c66d01800c08c4ff482cb388 |
| NOT-FLASHABLE-candidate-aliases-cpp.o | 402fa6b4aeb78667988b9ba7214c0cc9dcce65427ceac6120e805261b65431a3 |

The run was saved under the temporary path
`C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db`.
These hashes identify this run only; they do not establish provenance, runtime
ABI, tool dependency closure, or reproducibility. No firmware or device was
modified. A candidate adapter must keep the source verifier intact, substitute
the split owner and one explicit leaf in an isolated build, and account for
141 inputs rather than suppressing the existing 140-object check. Comparison
against this baseline and negative controls remain future work.
