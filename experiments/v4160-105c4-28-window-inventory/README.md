# 105c4: 28 candidate reference windows

This local inventory extracts the 28 address/length pairs documented in
`analysis/v4160-105c4-28-section-provider-local.zh-TW.md` from the pinned
76,800-byte reference BIN (linear base assumed `0x8000`). It checks the
reference SHA-256, count, total 400 bytes, bounds and non-overlap. The CLI
reads at most 76,801 bytes and handles short reads. The table is
transcribed from an earlier local study; it is not independent proof that the
selection or the assumed mapping is correct. `inspect` also accepts a custom
window sequence for testing; successful validation of such a sequence does not
mean it is the documented inventory. The test independently transcribes all
28 address/length pairs and the seven support-window byte strings reported in
the local study; comparing those strings to the reference does not repeat or
independently verify the historical link. A test also reads the SHA-256-pinned
published `experiments/v4160-105c4-return-window-replay/verify.py` as data (via
AST literal parsing, without executing it) and compares all 15 continuation
windows, 208 bytes, against this inventory. The full test suite thus requires
that exact published file. This is a consistency check, not a new link or
independent provenance for the byte strings. CLI tests also check missing,
truncated, extended and changed input in a temporary directory. The
`MissingImageTests` case can run independently without a reference image;
the full test suite requires it. Run the independent case with
`python test_verify.py MissingImageTests` (and `python -O test_verify.py MissingImageTests`).
OS errors include their type and errno in the CLI JSON; the filename is the
repository-relative reference path only when it matches the expected file,
and otherwise null. Injected open-permission and read-I/O errors check that
private details are not printed; these are host-side tests, not filesystem
permission or hardware tests.

Run `python -B test_verify.py` and `python -B -O test_verify.py` from this
directory. `python -B verify.py` prints reference windows but deliberately
exits 1 with `INCOMPLETE_FAIL_CLOSED` and `passed: false`. It does not compile,
link, compare ELF sections, validate relocations or prove ABI, CFG, runtime,
pure-C ownership or complete image equality. Output bytes are extracted from
the pinned reference itself; they are not independently verified candidates.
A successful inspection prints all 400 selected reference bytes, and the test
source contains seven recorded byte strings. Do not assume the nonzero exit
code prevents logs or artifacts from retaining those bytes; assess the applicable
permissions before publishing either the files or their output. If stdout fails,
the program cannot guarantee a JSON receipt. In particular, a buffered stdout
failure during interpreter shutdown can produce a diagnostic and exit code 120.
