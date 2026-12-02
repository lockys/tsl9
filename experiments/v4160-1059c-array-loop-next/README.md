# 0x1059c array-loop experiment — no match

The candidate uses a real three-element `volatile uint16_t` array, not pointer arithmetic across scalar members. It checks tag, then uses a bounded short-circuit loop that stops on the first nonzero array element, then checks the final byte. The algorithm is standard C; the Clang `used`, `noinline` and `section` attributes are nonstandard experiment plumbing. C++ adds `extern "C"`. No inline assembly, register binding, or injected instruction bytes are used. Variant 8 is an intentionally incorrect final predicate for the negative control.

Both C11 and C++17, using the exact ordered generator flags for unique owner `feature-state-records`, `src/native/receive/feature_state_records.c`, profile `queue-consumer-a0-a5`, produce the same 38-byte section:

`8345350091e99305450011467d1619c683d605008905fdda014582800345a500133515008280`

Reference `[0x1059c,0x105c4)` is all 40 bytes:

`8347350085e30357450019eb0357650001eb0357850009e78347a50093b717003e8582808147edbf`

Both fail the complete byte comparison, first difference zero-based offset 1, and lengths differ. No matching replacement is claimed. The verifier intentionally returns 1 and `passed:false` even when all checks complete.

`verify.py` derives the ordered flags from the pinned formal generator and owner manifest, compiles with compiler `-Oz`, and links an isolated `.leaf` at the original address with `--no-relax`. It checks ELF identity, sections, executable load mapping, symbol, local branch relocations and linker map. Receipts record commands and results; successful tool output is not retained. The candidate, reference, owner source, generator, manifest, compiler, linker, readelf, and complete resource-header inventory are pinned and checked before and after. `run.py` pins the verifier. This is not a hermetic or authenticated toolchain: Python, environment, dynamic dependencies and transient substitution are not authenticated; flag acceptance does not establish flag semantics. The header manifest was inherited from the earlier shape experiment.

Controls: wrong owner profile, compiled semantic mutant, mutated ELF content, and truncated ELF are rejected; valid self-comparison succeeds. Owner tests cover actual owner, wrong profile, and duplicate owner. Tests and verifier ran under normal and Python `-O`; both owner test runs passed (3 tests each), both verifier runs completed with expected exit 1. Python `-O` is not a different compiler optimization level. Static controls do not prove behavioral equivalence.

Offsets 4 and 10 are compile-time asserted for these profiles, but original object layout, alignment, live object storage, C effective type / C++ lifetime, permitted volatile accesses and volatile hardware semantics remain unproved. The real caller ABI and prototype are unproved; atomicity is not established. Even identical bytes would not prove integration. No full BIN claim, installation, target execution, emulation, or flashing.

Reproduce (each run creates a unique receipt):

```
python -B experiments/v4160-1059c-array-loop-next/test_profile.py
python -OB experiments/v4160-1059c-array-loop-next/test_profile.py
python -B experiments/v4160-1059c-array-loop-next/run.py
python -OB experiments/v4160-1059c-array-loop-next/run.py
```
