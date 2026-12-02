# Original-coordinate relocation arithmetic

Offline diagnostic, not a linker or integration test. `classify.py` consumes the unmodified JSON output of `v4160-fresh-tx-boundary-inventory-next/inventory.py`. It emits input relocations with fragment metadata, numeric coordinates where available, condition flags, membership and reason. Unsupported or invalid records are unknown; malformed top-level input fails closed.

For types 16/17/44/45 the conditional destination is `S + A`, with `P = fragment.start + offset`. `info=0` denotes local `STT_NOTYPE`, not a section symbol. Index 3 does not prove the symbol belongs to the owner section. The current JSON lacks an independently verifiable section mapping, so all local symbols remain unknown and no local `S` is guessed. Undefined global `info=16,index=0,value=0` uses the inventory's independent-link numerical `witness_address` as `S`, conditional on repeated occurrences agreeing. Signed addends are not truncated. Range and two-byte encoding alignment are checked; instruction bytes and runtime alignment are not.

**Trust boundary:** witness values are reported from independently linked helper ELFs, not an integrated provider. The JSON has no authenticated independent witness manifest: cross-record/profile checks detect inconsistent changes, but cannot detect coherent alteration of every occurrence. Tests use synthetic numbers and the same arithmetic model, not an independent linker, instruction, or section-mapping oracle. The output cannot prove provenance, provider binding, a placed graph, ABI or runtime behavior.

**Completeness is unverified**, even for empty or reduced relocation lists. The status indicates conditional numeric projection only; zero unknown records does not establish coverage. Schema-preserving truncation cannot be detected without an independently trusted manifest or original ELF comparison.

## Reproduce

Use a local Python 3 executable; `-B` prevents bytecode writes. Supply your own inventory. Redirect output only to a new file, never an existing one.

```powershell
python -B experiments/v4160-dispatch-reloc-original-coordinates-next/test_classify.py
python -B -O experiments/v4160-dispatch-reloc-original-coordinates-next/test_classify.py
python -B experiments/v4160-dispatch-reloc-original-coordinates-next/classify.py <inventory.json>
python -B -O experiments/v4160-dispatch-reloc-original-coordinates-next/classify.py <inventory.json>
```

The locally retained `fresh-inventory.json` contains absolute paths and is ignored by this directory's `.gitignore`; do not publish it. It is not modified by this diagnostic. For this input, both normal and `-O` modes produce, per profile, 1 inside, 84 outside and 214 unknown; completeness remains unverified. These are observations, not acceptance conditions. The seven synthetic tests cover arithmetic boundaries, invalid inputs, ambiguous local section indices, inconsistent and coherent witness changes, and empty or reduced lists; they do not validate the source inventory or provide an independent oracle.
