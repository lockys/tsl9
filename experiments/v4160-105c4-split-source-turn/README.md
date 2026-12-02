# 105c4 split-source turn — incomplete, fail closed

`python -B experiments/v4160-105c4-split-source-turn/check.py` and `python -B -O experiments/v4160-105c4-split-source-turn/check.py` report JSON and exit 1 with `passed: false`. No historical helper is imported or executed. No source or prior run is written.

The script reads and SHA-256 checks the formal unit, baseline, manifests, binary, prior C candidate, receipt, compiler and header. It checks the build-manifest entry and binary target bytes. It performs a unique, byte-exact replacement of the complete original `void` function by its `extern void` prototype in memory; all bytes outside the replaced range remain unchanged. This is a pinned-baseline check, not a general C parser or ABI proof. Snapshots are sequential, not atomic.

**Incomplete:** independent depfile and include-trace parser validation, original/split C11/C++17 preprocessing, gated compilation, ELF section/symbol/RELA comparison and semantic mutation tests are not implemented. No compiler is invoked; no object results or equivalence are claimed. Implement and validate those gates before enabling compilation. No target, hardware or simulator is used.
