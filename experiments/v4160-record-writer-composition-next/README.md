# Offline dispatcher–writer–restore composition

Run from the repository root:

```text
python experiments/v4160-record-writer-composition-next/test_composition.py
python -O experiments/v4160-record-writer-composition-next/test_composition.py
```

The test pins the 76,800-byte original image and its SHA-256 and checks selected decoded instructions. It stitches existing bounded instruction projections against separately compiled C models: entry `0x12a08`, getter, continuation and predicate, untagged dispatch, synthetic indirect-provider return, `0x12a50` writer call setup, the five-part `0x18ca4` writer, and `0x12a5e` restore. Each side starts with the same sparse little-endian byte RAM, and passes all writes and reads in chronological order across segment boundaries; the writer snapshots this RAM internally and publishes its result before restore. Full observed traces, segment projections and final RAM are compared. This is **not continuous CPU execution** or a full-register ABI proof; the independent instruction projections and C models can share errors.

Bank status reads use an explicit per-case synthetic sequence, not RAM or hardware MMIO, even when addresses alias. Mode 4 stops the writer after three status reads; restore then follows the assumed normal writer return. Seven fixed cases cover no bank, banks 0, 1 and 2, stack-record alias, writer overwrite of saved registers, and a synthetic provider write that changes a later restore read. The two alias cases additionally compare both paths against fixed, complete ordered event fixtures in `trace_fixtures.py`, independent of trace construction at runtime; independent derivation of those fixtures has not been established. Fixed checks cover call arguments, selected registers and return PC, modes, trace ordering, and RAM bytes. Three real compiled negative models check the specific missing status read and mode, changed writer-mask write, and incorrect restore read and register. These examples and mutants are bounded, not exhaustive; inactive predicate and tagged indirect paths remain outside this composition's coverage.

The indirect provider is not executed: it is assumed to return normally with the selected projected state intact; optional synthetic writes are modeled. The writer projection does not expose all registers: sp, s0 and the return link are assumed preserved, while unprojected caller registers retain synthetic inputs. Zero-filled unprojected registers are not established firmware behavior. Sparse RAM returns zero for missing bytes, accesses always succeed, unaligned accesses and 32-bit wrapping are allowed, and program bytes are separate from data. No faults, interrupts, concurrency, hardware side effects or real MMIO are modeled; these assumptions do not establish device behavior. No device is contacted and no existing source or BIN is modified.

The builders use MSVC and temporary files; `vswhere.exe` may be reported missing by the local Visual Studio initialization even when compilation succeeds. Python checks use explicit exceptions and therefore remain active under `-O`.
