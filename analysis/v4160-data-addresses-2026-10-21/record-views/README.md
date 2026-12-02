# Finite original record-word views: storage admission

Four12-byte source views can be represented as real RO storage with section-relative address labels. There is no storage-admission blocker in the checked baseline. This conclusion concerns source bytes and numeric addresses; it does not establish original whole-object extents, installed resident identity, callback ABI or execution.

The actual baseline is `callback-address-bindings-0b4a6ce2f7784943addbbae92d816c61/verification.json` (SHA256 `4902657856615eb9ce94db4c88e93c8d462441067505c1256e7035dce44f77be`). Both actual C/C++ ET_REL objects and numeric witnesses agree:660 nonempty allocated sections,8280 relocations and13 undefined symbols. This is the newer address-binding stage, so the earlier23-UND count is not reused.

| Original view | Original words | Actual materialization HI/own LOW |
|---|---|---|
| `19DE0..19DEC` | `8B90,0,85C8` | `887A/887E`, argument `a2` |
| `19DFC..19E08` | `0,888C,0` | `8FBC/8FC0`, argument `a3` |
| `1A668..1A674` | `10D30,10D2E,0` | `1237A/1237E`, argument `a1` |
| `1A674..1A680` | `10C36,11544,10C34` | `12372/12376`, argument `a2` |

Each of the four existing canonical names is actually UND and has exactly one HI23 reference plus its owned LOW24 in the current object. These counts are scoped to those actual named ELF references; derived aliases and opaque/transitive reads are not globally excluded. None of the four intervals overlaps current allocated storage. File/LOAD padding is not treated as storage.

All eight nonzero words point to unique actual code allocations. Each has a GLOBAL section-backed NOTYPE,size0 private entry at offset0, and its numeric-witness allocation reproduces the original source bytes:

| Target | Existing private anchor |
|---|---|
| `8B90` | `__tsl9v4160_residual_code_8b90` |
| `85C8` | `__tsl9v4160_residual_code_85c8` |
| `888C` | `__tsl9v4160_gatt_code_888c` |
| `10D30` | `__tsl9v4160_residual_entry_10d30` |
| `10D2E` | `__tsl9v4160_residual_entry_10d2e` |
| `10C36` | `__tsl9v4160_residual_entry_10c36` |
| `11544` | `__tsl9v4160_reachable_code_11544` |
| `10C34` | `__tsl9v4160_residual_entry_10c34` |

The recommended parent policy is four private OBJECT12 byte views, flagsALLOC/read-only, alignment4, with address-only NOTYPE,size0 labels at the real section starts. Preserve all48 original bytes: eight nonzero raw32 words and four null words. This adds **zero relocations** and explicitly requires the original VA layout. Gate every pointer against the exact original numeric target and its real code provider; reject ABS/FUNC substitutes, wrong offsets, widened/truncated views and overlapping storage. A canonical data-address binding can identify this real source storage without supplying a callback function signature or proving the runtime ABI.

An alternative symbolic representation is eight R_RISCV_32 records to these actual private anchors, addend0, with initial ET_REL pointer words0; null words need no records. Adding an anchor to an already nonzero original word would double-count the address and is invalid. The fixed-word policy is the proposal reviewed here; no new source component or ELF is emitted.

The two high views occupy the final24 bytes of the proposed larger read-domain gap `1A636..1A680`. Any parent read-domain carrier must subtract them, producing a50-byte prefix plus these two12-byte views. This report does not admit or generate the other read-domain carriers.

The two preceding sealed source proofs establish conditional V1.31 word consumers. This scope additionally traces the formerly untraced role-record field+8: `45BAE` loads the pointer at `20002FF0`, `45BB2` loads word+8, and `45BBE` calls it with values preserved from enclosing entry `a1,a2,a3,a4` into `a0,a1,a2,a3`. The loaded function is guarded against zero, but this local sequence has no saved-record-pointer zero guard before its+8 read. A readable nonnull saved pointer is therefore an explicit condition. The old seal remains unchanged.

For all four records, demonstrated reference consumer unions are offsets `[0,4)`, `[4,8)`, `[8,12)`, each conditional on its path and retained pointer state. This is not one unconditional12-byte read or an exclusive maximum extent. The record pointers are saved for later reads rather than copied; initialization, mutation, alias and IRQ interleaving remain unknown for the original device. These limits do not prevent preserving the observed bytes as a finite source view, and preserving them does not remove those runtime obligations.

Replay from the workspace root:

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-data-addresses-2026-10-21/record-views/check-views.py --check
```

The checker parses both current objects/witnesses, verifies actual target metadata/source bytes and all four named references, validates two earlier seals, rederives the new raw callback window and rejects14 host metadata/counterexample mutations. Those counterexamples are host copies of proposal/provider metadata, not compiled target fixtures. No native, ROOT, D or earlier seal is modified; no network, target execution, emulation, hardware result or OTA-readiness claim occurs.
