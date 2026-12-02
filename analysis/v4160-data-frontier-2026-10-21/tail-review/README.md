# Independent tail-data review

PASS, no blocking findings, for finite literal storage identity and retention of
the two open first-index domains. Parent `tail-data/check-tail.py --check` was
inspected and replayed read only; its report is byte-exact. Parent files remain
unchanged. This review independently reads the original bytes and both actual
current ELF objects/witnesses, rather than accepting the parent's passed flag.

Original1A69C..1A6A1 is `31 32 33 34 00` (`1234` plus NUL), SHA256
`94e7dd2d7ca2487ff2b04d7cbb490139bb9a2b5ce798348f02ca0a29abd4eff1`.
131A8 sets a2=4;131AA/131AE materializes a1=1A69C;131B4 is C.JALR a5.
At131A4 a0 is loaded throughGP+84, then incremented by12 at131B2. The requested
count4 excludes NUL, while the explicit reconstructed literal array contains5B.
A new GLOBAL STT_OBJECT,size5,offset0 in real RO PROGBITS/flags2/align1 is a valid
storage-identity proposal. It is not proof of original C object extent, purpose,
original callee read length, or ABI, and must not become an ABS alias or function
binding. Current allocations have zero overlap with these5B.

Nominal4004C requires a qualification: s1 is set to40000 at1316E, but opaque
JALR13188 occurs before `LW a5,76(s1)` at131A6. Therefore the slot calculation
assumes that prior call preserves s1. The parent's `opaque_slot_address` field
is interpreted as this nominal slot, not a proven unconditional actual callee.
This qualification is explicit in the independent machine report; the parent
source/report is preserved, and the proposed provider supplies only data.

At17832, a5 is freshly loaded with unsigned byte GP+370. SLLI2, base1AAE8,
ADD and compressed LW at17844 produce a conservative1024B first-read domain.
Only280 source bytes remain before1AC00: missing744B. ADDI/REM7/writeback occurs
later at17856/1785A/17868 and cannot constrain the preceding first sample.

AtA146, fresh unsigned byte GP+176 is shifted left1, added to1AB48, then read by
LHU atA158. This needs512B; source has184B, missing328B. No reset/global writer,
alias or lifetime invariant is supplied to narrow that first fresh index. Neither
table provider is justified and neither missing tail may be fabricated.

Independent actual-artifact checks cover C/C++641 nonempty allocations,
8,107 RELA,30 UND, object/witness hashes, three unique canonical HI/own-LOW_I
pairs, all three real UND identities, and20 critical raw instructions in their
unique witness code storage. Both objects are byte-identical. Seven additional
static raw mutations test this reviewer's snapshot gate; they are not mutant-ELF
or target execution. The full table byte unions are independently enumerated
over every U8 index, without changing original code or inventing a guard.

Replay from any directory:

```powershell
python -B path/to/tail-review/check-review.py --check
```

Replay rechecks sources, actual artifacts and the inspected parent's read-only
proof, then compares the independent report and seal members. This scope creates
no native/provider/BIN or hardware/OTA result; it does not modify ROOT, D, parent
files, or earlier sealed scopes. There is no network, target execution or emulator.
