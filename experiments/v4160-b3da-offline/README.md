# B3DA isolated C candidate

The SHA-256 pinned v4.1.60 image contains `171500200355c5b18280` at
`0xb3da`: `auipc a0,0x20001; lhu a0,-1252(a0); c.jr ra`. At that PC the
load address is `0x2000bef6`; the instruction zero-extends a halfword.
Existing owner `src/native/receive/state_leaf_reads.c` already implements this
leaf using assembly. `candidate.c` proposes a separate C implementation, not a
change to the formal owner.

`test_verify_compiled.py` compiles the candidate under C11 and C++17 with
`-Oz -fpic -mno-relax` and links it at the original PC with the numeric data
witness above. Both isolated linked sections match the ten original bytes.
Signed load, increment, constant, and witness +2 controls do not match. The
original image and two LLVM executables are hash checked; transitive compiler
and helper dependencies are not completely pinned. Test the controls using:

```
python -B experiments/v4160-b3da-offline/test_verify_compiled.py
python -OB experiments/v4160-b3da-offline/test_verify_compiled.py
python -B experiments/v4160-b3da-offline/test_original_caller.py
python -OB experiments/v4160-b3da-offline/test_original_caller.py
python -B experiments/v4160-b3da-offline/test_link_original_caller.py
python -OB experiments/v4160-b3da-offline/test_link_original_caller.py
python -B experiments/v4160-b3da-offline/test_owner_split_diagnostic.py
python -OB experiments/v4160-b3da-offline/test_owner_split_diagnostic.py
python -B experiments/v4160-b3da-offline/test_aggregate_split_probe.py
python -OB experiments/v4160-b3da-offline/test_aggregate_split_probe.py
python -B experiments/v4160-b3da-offline/test_full_graph_probe.py
python -OB experiments/v4160-b3da-offline/test_full_graph_probe.py
python -B experiments/v4160-b3da-offline/test_fresh_graph_probe.py
python -OB experiments/v4160-b3da-offline/test_fresh_graph_probe.py
python -B experiments/v4160-b3da-offline/test_caller_pack_projection.py
python -OB experiments/v4160-b3da-offline/test_caller_pack_projection.py
```

The pinned image contains JAL `ef70df9a` at `0x13a2e` targeting `0xb3da`.
A syntactic scan of every two-byte-aligned four-byte window finds only that
JAL; the scan can interpret data as instructions and cannot discover indirect
calls, non-JAL transfers, reachability, or all callers. The saved C and C++
aggregate objects contain one `R_RISCV_JAL` relocation in the real caller
section at offset 4. A diagnostic strict-undefined link retains that section
and the candidate at their original addresses; both match the original BIN.
Missing or duplicated candidate, missing data witness, wrong data witness and
actual relocation offset/type/addend mutations are detected. All other input
sections are discarded: this is not full graph integration. The saved
aggregate's provenance and the complete compiler dependency closure remain
unverified. The owner-split diagnostic removes the original definition from a
temporary copy and recompiles it using manifest flags: each profile preserves
48 other section projections relative to the unmodified owner. Separately,
the candidate with manifest flags plus `-fpic -nostdinc` links to the original
bytes, whereas the manifest flags plus `-nostdinc` without `-fpic` produce
`37c50020035565ef8280`. This demonstrates that the isolated byte match does
not establish compatibility with the unchanged formal profile; the projection
also does not compare all object metadata. `aggregate_split_probe.py` rebuilds
the saved 140-input aggregate byte-for-byte and substitutes the split owner and
candidate as 141 inputs. C and C++ non-target allocated-section, relocation,
and defined-global projections match their baselines; all 72 aliases are
checked, with wrong-alias, missing-definition and duplicate-definition
controls. The target remains unplaced and carries two unresolved PC-relative
relocations. The projection helper is pinned to the AB72 experiment, but its
own transitive dependencies are not completely pinned; local symbols and all
object metadata are not compared.

`full_graph_probe.py` diagnostically places the baseline and candidate with
85 individually compiled dispatcher fragments and four default bytes taken
from the same BIN. Each language profile covers 6,364 selected sections and
76,800 bytes, with no differences from the BIN and with the original caller
JAL targeting the candidate. A separate limited decoder for original caller
instructions 0x13a32–0x13a4c projects the post-return halfword into two stack
bytes: `(old37 & 31) | ((h & 7) << 5)` and `(h >> 3) & 255`.
It tests all 65536 halfwords with four prior byte values, plus every prior byte
with six boundary values and three wrapping synthetic stack addresses (266752
cases). The read-then-write event order is checked; the test assumes successful
ordinary RAM accesses and does not establish call reachability or field meaning.

All 72 candidate alias bindings are checked again
after placement, requiring unique global/weak alias and target symbols; real
placed-ELF alias-value and duplicate-name mutations are rejected. Wrong
data witness and candidate byte mutations are detected; a selected non-target
caller mutation is detected by both the full reference comparison and the
paired baseline/candidate snapshots. `fresh_graph_probe.py` rebuilds a stock
baseline in a new temporary directory before replaying this graph, reusing a
pinned helper with explicit module-binding checks; the stock verifier, source
support, tool executables and aggregate hashes are checked, but not every
transitive dependency. Section-backed aliases still depend on assumed offsets; the RAM
address remains a numeric witness. The graph excludes other allocated
sections, has no PT_LOAD, does not prove provider ABI, runtime, independence
from the BIN or flashability, and is not an integration into the formal build.
Results assume a readable, suitably aligned 16-bit object at the
witness address; the address is not evidence of device memory
ownership, runtime behavior, the ABI, or an integrated or flashable image.
The standalone verifier deliberately reports `passed=false` and exits 1.
