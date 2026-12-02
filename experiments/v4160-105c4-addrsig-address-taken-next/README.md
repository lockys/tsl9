# 105c4 address-taken addrsig: offline observation

This isolated experiment does **not** establish formal equivalence or modify formal sources. It compiles the entire original owner, the existing pure-C `leaf.c`, that leaf plus a used pointer to the provider, a used pointer to a different undefined symbol (negative), and `-DNEGATIVE` leaf. The original baseline leaf with no pointer is also the no-reference control. Each object is parsed independently as ELF32 RISC-V ET_REL; its `.llvm_addrsig` must link to its own symbol table, and the reviewed strict adapter validates the entries. No output object from `ld -r` is interpreted. The compiler is invoked offline; generated target code is neither run nor emulated or flashed. No installation is performed.

## Reproduce

From the repository root on the pinned Windows host:

```
python -B experiments/v4160-105c4-addrsig-address-taken-next/probe.py
python -OB experiments/v4160-105c4-addrsig-address-taken-next/probe.py
python -B experiments/v4160-105c4-addrsig-address-taken-next/test_probe.py
python -OB experiments/v4160-105c4-addrsig-address-taken-next/test_probe.py
```

Successful stdout is a JSON observation, not a formal pass. `receipt.json` and `receipt-opt.json` are the matching normal and optimized observations from this host. An error emits only its type and an incomplete status, exits nonzero, and does not reveal diagnostic paths. No compiler argv or stderr is published. Temporary objects are created in a fresh system temporary directory and removed on exit; filesystem permissions depend on the host, so do not run on an untrusted shared host. Inputs and tools are snapshotted/checked before and after, not atomically.

## Results, both formal ordered profiles

The original owner has 112 signature entries, including the provider. The `experiments/v4160-new-leaf-turn/leaf.c` candidate **already includes the provider** (`05`) despite no pointer. This is not the earlier `experiments/v4160-105c4-formal-transform-proof/leaf.c` baseline, whose retained object has zero addrsig entries: the sources, attributes and experimental flags differ, so these observations do not isolate the cause. The address-taken leaf has provider and `taken_pointer` (`0607`); wrong-symbol control has provider, undefined `other_leaf`, and `taken_pointer` (`060807`). Indices are object-local and do not carry identity across symbol tables. Thus this suggestion does not newly make the provider address-significant relative to this particular used-leaf baseline. The `NEGATIVE` leaf also lists the provider, but has different code.

Original, baseline, address-taken and wrong-symbol provider code bytes match the reference `034535007115133515008280`; NEGATIVE is `034535006d15133515008280`. The address-taken object adds a four-byte writable allocated `.sdata` section initialized to zero plus type-1 relocation at offset zero to the provider; the wrong-symbol control has the same data shape but relocates to `other_leaf`. Baseline and NEGATIVE have neither. Full section and relocation inventories, reference bytes, symbol identities, indices, and hashes are in the receipts. `data_sections_new_vs_original` is a name-based inventory, not a bytewise proof that similarly named original data is identical.

The extra section can affect placement, alignment, memory consumption, relocations, and reachability/garbage collection if retained; `used` forces compiler emission, not necessarily linker retention. A retained relocation can keep its target reachable, while an unrooted data section may be discarded. Actual GC, ICF, final layout, caller ABI and full firmware link were **not** tested here, so no claim is made about their outcomes. The wrong-symbol undefined reference would require resolution in a strict final link; none was attempted.

## Trust and scope

The manifest, owner, leaf, reference binary and compiler hash are pinned by the reviewed prior module; both its hash and the strict adapter hash are pinned here. Compiler hash equality does not establish compiler provenance or trust. Python, OS, DLLs, compiler resource headers and original owner's transitive project headers are not pinned. The manifest's exact ordered C/C++ flags are pinned through the manifest hash; experiment-only rename, `-nostdinc`, and `-DNEGATIVE` flags are explicitly listed in the receipt and are **not** formal build flags. Generated pointer source is an experimental addition, not a formal source modification. The ELF parser is a bounded existing implementation, not a general-purpose validator; all malformed or unexpected inputs fail closed. Tests exercise real compiles in normal and optimized Python and malformed input rejection; they do not prove parser correctness or full build equivalence.
