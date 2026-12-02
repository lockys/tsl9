# 0x146c6 bounded candidate

Static analysis of actual decoded BIN mapped at 0x8000 and actual `src/native/receive/ota_dispatch_146ac.inc`. The half-open interval [0x146c6, 0x146e4) ends **before** the next JAL. The preceding d472 call is not executed or modeled: the candidate accepts its unknown returned x10 and the ordinary frame bytes as they stand after that call. It assumes the call returned to this point; no ABI preservation, reachability, callee effects, or prior memory contents are inferred.

| PC | decoded instruction |
|---|---|
| 146c6 | c.lwsp x15,68(x2) |
| 146c8 | slli x14,x10,30 |
| 146cc | c.srli x10,2 |
| 146ce | c.slli x15,2 |
| 146d0 | c.srli x15,2 |
| 146d2 | c.or x15,x14 |
| 146d4 | c.swsp x15,68(x2) |
| 146d6 | c.lwsp x15,72(x2) |
| 146d8 | andi x10,x10,127 |
| 146dc | andi x15,x15,-128 |
| 146e0 | c.or x10,x15 |
| 146e2 | c.swsp x10,72(x2) |

`candidate.c` returns **all** modified registers x10, x14, x15; other registers, including x2 and x1, are unchanged within the interval. Frame bytes 68..75 contain the two resulting little-endian words; all other frame bytes are unchanged. Inputs are arbitrary post-call x10 and post-call frame contents. Require CHAR_BIT=8, uint32_t, an accessible ordinary nonvolatile frame of at least 76 bytes, no alias with the returned result, and aligned, nonwrapping target addresses sp+68 and sp+72. The C byte-array representation itself has no alignment requirement. No MMIO, faults, concurrent modification or external aliases are modeled. Shifts use unsigned `uintmax_t`; casts to uint32_t provide RV32 truncation.

`verify.py` pins full actual BIN, source and candidate by size and SHA-256 separately both before and after success or failure; these are local identity checks, not authenticity or atomicity guarantees. Its bit decoder uses only BIN bytes, not the source or listing; source instruction order is checked independently. The actual byte guard covers every bit in the interval, and tests flip each bit of the actual code against that guard. Mutated source and candidate negatives, per-input pre/post failures, and command-line behavior are tested. Candidate identity pinning detects edits but is not a semantic C proof. No compiler, C execution, target simulation, or hardware is used. This is a static candidate, not an equivalence or runtime proof.

Run from this directory: `python -B -m unittest -v` and `python -B -O -m unittest -v`. `python -B verify.py` emits JSON and deliberately exits 1 with `passed: false` even when bounded static checks pass; unknown/duplicate arguments likewise fail closed. `--force-false` exercises analysis failure; `--force` does not change the global result.
