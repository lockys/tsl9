# 0x105d0 register-allocation exploration (incomplete)

This is a local experiment, not a source reconstruction or a proof. The pinned 28-byte reference is `8347750091eb0357850009e78347a50093b717003e8582808147edbf` at 0x105d0 in the SHA-256-pinned decoded V4.1.60 image. `verify.py` pins the image, source, compiler, linker and readelf, compiles RV32IMAC/Zicsr ILP32 `-Oz`, and links each complete function in place without relaxation. It compares the entire linked function section, not the ELF container, with the reference. It checks object and executable section/symbol identity, relocations, map ownership and RX mapping. Its fresh temporary directory, whitelist environment and 30-second subprocess timeout do not protect against a hostile host; on Windows a timeout may leave child processes.

| Variant | Investigation | C11 / C++17 complete function length | First differing byte (offset / address) | Match |
|---|---|---:|---|---|
| 0 | structure, short circuit | 26 / 26 | 1 / 0x105d1 | no |
| 1 | `register` local | 26 / 26 | 1 / 0x105d1 | no |
| 2 | signed integer promotions | 26 / 26 | 1 / 0x105d1 | no |
| 3 | unsigned comparison | 26 / 26 | 1 / 0x105d1 | no |
| 4 | character indexing and halfword access | 26 / 26 | 1 / 0x105d1 | no |
| 5 | inline ISO C comparison | 26 / 26 | 1 / 0x105d1 | no |
| 6 | compare and XOR | 26 / 26 | 1 / 0x105d1 | no |
| 7 | arithmetic boolean | 26 / 26 | 1 / 0x105d1 | no |

All 16 outputs were `8345750081e58355850099c1014582800345a500133515008280`. The reference first uses a5 for the byte and branches to a shared zero path; these candidates use a1 and a different control-flow layout. `register` has no binding and is only present in C11; the C++17 spelling omits it because C++17 removed this storage class. This is a finite exploration, not evidence that no ISO C source can match.

The expected read sequence is volatile byte at offset 7, conditionally volatile halfword at 8, conditionally volatile byte at 10. A valid aligned live struct object with matching target layout, legal effective type/lifetime, normal accesses and no data races is required. The indexing variant accesses the existing halfword object via its correct type. Volatile does not imply atomicity or MMIO equivalence. Source-level sequencing is reviewed, not dynamically measured.

Run `python -B experiments/v4160-105d0-register-alloc-turn/verify.py` and `python -OB experiments/v4160-105d0-register-alloc-turn/verify.py`. Both completed the 16 cases, exiting 1 with `passed:false` intentionally. The verifier also compiles and links an incorrect constant-zero mutant, confirms its 4-byte machine code and rejects it by the full binary comparator; it separately exercises equal-size mutated bytes and an exact match. This **does not** implement the requested compiled semantic negative oracle: the mutant's all-zero counterexample (expected 1, actual 0) is only a static observation. No actual volatile-read semantic mutation test has been performed. Consequently the requested verification remains incomplete. No target or hardware execution was performed, and no formal source or previous outputs were modified.
