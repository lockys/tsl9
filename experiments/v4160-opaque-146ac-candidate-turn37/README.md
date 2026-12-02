# 0x146ac continuation candidate

`candidate.c` models `[0x146ac,0x146c2)`, after d4ea returns and before d472 is called. Its result explicitly exposes x10 (the updated word), x14 (`0xf003ffff`) and x15 (`(d4ea_a0 & 1023) << 18`). All other registers are unchanged by this interval. Arithmetic shifts use `uintmax_t` to avoid signed integer promotions. The stack is ordinary nonvolatile memory, at least 72 bytes, not aliasing the result; bytes 68–71 are little-endian. This abstraction does not claim volatile/MMIO or atomic equivalence.

`verify.py` pins the BIN, formal source, source snapshot and candidate; checks literal bytes, decoding, formal source structure and candidate structure; and applies negative mutations directly to those checkers. All inputs are independently read before and after, including on exceptions. The checks are static evidence only, not a proof of C equivalence. No C compilation or execution is performed. The CLI emits JSON with `passed: false` and exits 1 for ALL, including with `--force`; `--force-false` injects a failure, and unknown arguments are rejected. `static_checks_passed` reports the narrower checks separately.

Run `test_verify.py` with the indexed Python normally and with `-O`. The tests exercise the CLI, source mutations and post-read drift on exceptions.
