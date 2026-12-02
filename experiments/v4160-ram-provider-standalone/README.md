# Standalone RAM-provider metadata inventory

This is a stdlib-only adaptation of `experiments/v4160-two-leaf-offline/ram_provider_inventory.py`. It inventories **caller-supplied ELF-derived metadata**, not device memory. It does not read ELF files, build a graph, verify provenance, or include firmware. An external ELF parser/exporter must supply complete and accurate metadata; fabricated or omitted entries can produce a misleading result. No real-device or RAM ownership claim follows from a pass.

## JSON interface

Provide one UTF-8 JSON object with `kind` (1 = ET_REL, 2 = ET_EXEC), `sections`, and `symbols`. All numeric fields must be JSON unsigned 32-bit integers (decimal, not strings or hexadecimal JSON literals). All fields shown are required, even for empty names or unused entries. Sections must include the ELF null section and be in section-index order, with each `index` equal to its array position. For each symbol, `index` is its ELF section index (`st_shndx`), `value` is `st_value`, `size` is `st_size`, and `info` is `st_info`. Section fields correspond to `sh_name` resolved to text, `sh_flags`, `sh_addr`, `sh_size`, and `sh_type`. Export all symbols, including absolute, undefined and special-index entries; omit none for a meaningful result. Ordinary nonzero symbol indices must reference a supplied section. Reserved indices 0xff00–0xfffe are classified as special except 0xfff1 (absolute); 0xffff (SHN_XINDEX) and indices above it are rejected. Extended-index resolution is not supported. TLS symbols (`st_info & 0xf == 6`) are unsupported and rejected for both ELF kinds and all section indices: their values must not be interpreted as ordinary target addresses.

Only the documented fields are accepted; duplicate JSON keys are rejected. The CLI limits input to 8 MiB, nesting to three object/array levels, sections to 10,000, symbols to 100,000, and each name to 4,096 characters. Section zero must have an empty name and all numeric fields zero. The mutation controls require room for one additional section and symbol. These bounds reduce accidental or hostile input resource use but are not a security sandbox; use trusted exporters and appropriate OS resource limits.

Minimal **synthetic** passing example (decimal values):

```json
{
  "kind": 2,
  "sections": [{"index": 0, "name": "", "flags": 0, "address": 0, "size": 0, "type": 0}],
  "symbols": [
    {"name": "tsl9_ab72_data", "index": 65521, "value": 536919783, "size": 0, "info": 0},
    {"name": "tsl9_b3da_data", "index": 65521, "value": 536919798, "size": 0, "info": 0}
  ]
}
```

Run `python ram_inventory.py input.json` to print the inventory, or add `--verify-placed` to require the original diagnostic ET_EXEC witness policy and execute six in-memory metadata mutation controls. Invalid input or failed verification exits 1; success exits 0. Output JSON has allocated sections, all classified symbols, per-target hits, and, when requested, the control names. The tool deliberately does not claim an ELF SHA-256: it has no ELF bytes to hash. The original graph result and real-ELF capture are not reproduced.

## Scope and checks

Targets are half-open `[0x2000bee7, 0x2000bee8)` and `[0x2000bef6, 0x2000bef8)`. Allocated sections (`flags & 2`) are checked as absolute only for ET_EXEC; ET_REL section-backed symbols are offsets, checked for containment but not mapped to target addresses. ET_EXEC section-backed symbols must be contained by their section. Absolute and section-backed symbols with known addresses count as hits, including zero-sized symbols whose value lies within a target; undefined and special symbols do not. All section ranges, including nonallocated sections, must fit within the 32-bit address space. Ranges use 32-bit bounds and half-open overlap.

The optional policy requires exactly one zero-sized absolute symbol for each named witness at its expected address, no allocated-section overlap at either target, and no other target symbol. It does not check symbol `info`. It is tailored to the original diagnostic linker's numeric witnesses, not a general provider validity test. Mutation controls check duplicate, wrong value, nonzero size, undefined witness, allocated overlap, and extra symbol; they mutate copies of metadata, not ELF bytes. Input validation additionally rejects malformed fields and inconsistent section indices.

No program headers, startup initialization, runtime allocation, device state, firmware provenance, or provider ABI are checked. ET_REL target section non-hits do not imply absence at runtime. In particular, absolute-value symbols are numeric values, not evidence of allocated storage. The inventory does not establish the authenticity or completeness of the supplied metadata.

## Tests

From this directory, run:

```sh
python -B -m unittest -v test_ram_inventory
python -B -O -m unittest -v test_ram_inventory
```

The synthetic tests require no firmware or external packages and include CLI failures and boundary/negative controls. The optional differential requires Python 3.10 or newer; the local tests were run with Python 3.11.

## Optional ELF differential and publication gate

The differential depends on **both** `experiments/v4160-two-leaf-offline/ram_provider_inventory.py` and `src/native/tx_candidate/postpass/elf32.py`. The original inventory and parser are present at those paths in the local checkout used for the differential; they are not contained in this standalone directory. A publication containing only this directory cannot run that differential without separately obtaining both exact dependencies. The original inventory's graph-building CLI has additional dependencies and is not part of this standalone tool. These legacy dependencies are for trusted test inputs only. The gate checks both exact byte snapshots before executing either dependency, then executes those snapshots; any mismatch fails. The pinned local SHA-256 values are respectively `e23c067175f0c0947f24638776231a094726281a2d6ebd365ede1d3ee1352776` and `00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141`. These pins establish byte identity, not authorship, provenance, or parser correctness. Missing dependencies fail when the differential is invoked; an ordinary suite without an ELF may skip it.

For an optional existing **trusted** ELF set `RAM_PROVIDER_ELF` to its path, then run:

```sh
python -B -m unittest -v test_real_elf_differential
python -B -O -m unittest -v test_real_elf_differential
```

If no fixture and no generation are selected, the test skips: a green suite is not ELF evidence. An existing fixture that rejects is compared but cannot exercise the policy mutations.

For the local differential gate, set `RAM_PROVIDER_REQUIRED=1`, `RAM_PROVIDER_GENERATE=1`, `RAM_PROVIDER_CLANG` to a RISC-V-capable clang executable and `RAM_PROVIDER_LD` to ld.lld, then run both commands above. Missing tools, dependencies, generated cases, or a passing witness fail the gate. If `RAM_PROVIDER_ELF` is also set, that existing fixture must pass too. Passing this gate does not establish authorship, redistribution rights, or approval to publish the inputs or dependencies. Generation creates synthetic RISC-V ELFs: a baseline, section-overlap and extra-symbol negatives, an ET_REL with section offsets, and ET_EXEC section-backed symbols crossing or touching the target boundary. A zero-size symbol at the target start is a hit even when its section merely touches the target; one at the target end is not. Parsed end-of-section symbols are also mutated to exceed containment and both inventories must reject them. It does not use firmware or establish device placement. The default temporary directory is removed; set `RAM_PROVIDER_KEEP_DIR` to a **new, nonexistent** directory to retain generated sources, linker scripts, objects and ELFs for inspection (the caller must delete it). Never use this to retain a supplied sensitive ELF. Each comparison prints its origin, SHA-256 before/after, target-hit counts and policy result. Logs can expose local paths and artifact fingerprints; review them before sharing. The baseline must pass with one witness per target; both target-hit ELFs must reject for the intended reasons. Both original and standalone six-control functions run, and each corresponding mutation is applied to real parsed metadata and compared through both inventories and policies. TLS, SHN_XINDEX and invalid indices are standalone validation controls only: the original does not enforce those rules.

The gate prints the selected tool versions and each invocation. Generation uses `clang --target=riscv32 -march=rv32imc -mabi=ilp32 -c <source> -o <object>` and, except for ET_REL, `ld.lld -m elf32lriscv -T <script> <object> -o <elf>`. The local run used Android NDK 27.1.12297006 clang 18.0.2 and LLD 18.0.2; tool versions are recorded, not pinned or independently authenticated. Generated fixture hashes identify that run, not universally reproducible outputs.

The parser is shared, so this is not independent parser validation. Only trusted, regular ELF files up to 8 MiB are accepted; preflight limits sections to 10,000 and symbol and relocation entries to 100,000 each before parsing. These precautions differ from the JSON CLI limits and do not provide robust hostile-parser limits: **untrusted ELF is not supported**. Use OS isolation/resource limits where appropriate. ELF32 little-endian RISC-V and RELA are supported; extended numbering, DYNSYM, SYMTAB_SHNDX, TLS and SHN_XINDEX are unsupported.

A prior existing diagnostic ELF had SHA-256 `c6ee1daffef5ab211dac4175b1becef09894e2dfa26880c7ff07147f4c693185`, 7 sections, 2 allocated sections and 8 symbols; neither target had hits and both policies rejected missing `tsl9_ab72_data`. It was not a passing fixture. The historical three-leaf ELF was temporary and its availability is not established.
