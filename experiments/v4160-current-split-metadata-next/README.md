# Current baseline split metadata diagnostic

This wrapper runs the existing split-metadata diagnostic against the specified local baseline in an isolated temporary directory. It emits a bounded summary and remains fail-closed; its synthetic tests exercise rejected and incomplete cases. It is not an independent ELF parser or a device test.

The recorded normal and optimized runs for this baseline observed, in both C and C++ and before and after aliasing, two additional local `$d` symbol rows in the candidate: one associated with `.comment` and one with the absolute section index. Owner, split and leaf input addrsig streams were 224, 222 and 1 bytes, with 112, 111 and 1 decoded entries. The decoded input identity multisets matched under the diagnostic's section mapping, but aggregate addrsig identity remained unresolved. These observations do not justify changing or bypassing the strict comparisons.

The baseline, compiler, helper and existing diagnostic are local dependencies; this experiment is not a self-contained build or a flashability, ABI, reachability or hardware-equivalence proof. Run the synthetic tests from the repository root using `python -B -m unittest discover -s experiments/v4160-current-split-metadata-next`, and repeat with `python -B -O`.
