# Independent original-literal provider assessment

The existing-section alias proposal is not valid: neither actual current C/C++
object allocations nor their numeric witnesses contain storage in
`[0x1AB1C,0x1AB32)`. The canonical symbol is still a real GLOBAL NOTYPE UND.
The prior relative table ends exactly at 1AB1C; the next captured RO fragment
starts at 1AB34. Neither provides these missing 22 bytes.

A new dedicated read-only byte-array provider is justified for the original
expected literal's **storage and identity**. Original ID2966 bytes are exactly
`CH32V20x_BLE_LIB_V1.3` followed by NUL, 22 bytes, SHA256
`bb0bd594076914c9042b8d8bcc9c6e50e2d615233634c7a6cd2b1ad485e78c45`.
The proposed canonical definition is GLOBAL STT_OBJECT, size22, section-relative
offset0 in real ALLOC-only PROGBITS, alignment1, fixed original VA1AB1C. It must
not be ABS, a numeric alias, a code view, or a duplicate of old storage. The
two bytes at 1AB32..1AB34 are outside the proposed carrier and are not included.

This 22-byte array is an explicit reconstructed representation of observed
prefix plus NUL. It is not a claim about the original C declaration, maximum
object extent, whether the callee reads NUL, or maximum ROM read length. Those
facts are not needed to supply these original literal bytes, and remain open.
An actual stage can resolve this one data symbol only after checking the new
definition and original storage. No provider or new native artifact was created
by this review; the current actual image still has 31 UND.

The independently reread original caller has `C.LI a2,21` at199FA,
`AUIPC a1` at199FC and its own `ADDI a1,a1,288` at19A00, computing1AB1C.
At19A04 it calls a5, previously loaded from nominal4003C; a0 was loaded from
nominal40034. No instruction rewrites a1/a2 between the pair and call. A nonzero
full-word a0 afterward branches to19A0A; zero locally loops at19A08. These are
observed registers and control flow, not proof of an original C function type.
No candidate ROM, SDK ABI, or candidate marker is used to justify the data.

The checker independently parses both current objects and witnesses and checks
their receipt hashes, source SHA, 640 nonempty allocated sections, 8,107 RELA,
31 UND, the sole canonical HI relocation and its own LOW_I, and the original
caller bytes in the witness. An additional empty allocated `.text` section has
zero storage and is recorded separately. The original whole-image scan finds
one halfword-aligned adjacent AUIPC/ADDI candidate for1AB1C, at199FC. Raw absolute
word occurrences are reported separately. This limited scan is not proof that
no non-adjacent materialization, integer alias, external mutation, or arbitrary
runtime reference can exist.

Eleven static negative fixtures reject wrong proposed type/extent/offset/flags,
ABS, data bytes, and mutated caller length/materialization. They test the stated
proposal predicate and source snapshot; no modified target ELF was linked or
executed. A future stage must independently verify641 nonempty allocations,
old640 storage unchanged, new22B exact, all8,107 semantic relocations retained,
and exactly old UND minus this name (30), with every other provider/obligation
unchanged. ROM and original ABI are still unresolved.

`review.json` contains exact source paths, hashes, actual ELF fields, raw caller,
scan results, proposal metadata, limitations, and stage requirements. Replay:

```powershell
python -B path/to/independent-literal/check-literal.py --check
```

This is static host analysis only: no firmware, rebuilt RV32, emulator, network,
hardware, flash, ROOT source, or D destination was executed or modified.
