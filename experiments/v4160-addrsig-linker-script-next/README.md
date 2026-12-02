# KEEP addrsig differential (offline)

Result: **INCOMPLETE_FAIL_CLOSED; not a repair**. No formal gate was changed or run. The experiment does not establish entry identity or semantic equivalence; invalid links already rule out a successful repair.

The pinned previous parser compiles the full owner, its generated split, and leaf under the two manifest profiles. It verifies each input's linked symtab and target bytes against the pinned BIN, then pairs `ld.lld -m elf32lriscv -r --no-relax` with the identical command plus `-T` and `SECTIONS { .llvm_addrsig : { KEEP(*(.llvm_addrsig)) } }`. Inputs are owner, split, leaf, and split+leaf in that order. Only system-temporary artifacts are created; no generated target is executed. JSON on stdout contains the full raw bytes, section records, symbol tables, numeric candidate ordinals and relocation records. A numeric lookup when sh_link is zero is explicitly not an identity claim.

## Results

Both profiles produced the same observations below. Each input addrsig linked to its real symtab. Each output addrsig was type `0x6fff4c03` and had `sh_link=0`, for both control and KEEP. All streams were well-formed ULEB32 and their numeric ordinals were in bounds, but cannot be resolved as linked identities.

| Input | output symtab section index | addrsig bytes | entries | control vs KEEP raw bytes |
|---|---:|---:|---:|---|
| owner | 204 | 224 | 112 | identical |
| split | 203 | 222 | 111 | identical |
| leaf | 7 | 1 | 1 | identical (`05`) |
| split+leaf | 204 | 223 | 112 | identical |

The JSON field `exact_equal` reports equality (true means equal). Exact section and symbol records differ between control and KEEP for all cases; exact relocation records differ except for leaf. These strict comparisons include indices and offsets, so they do not by themselves prove semantic differences. Detailed records and raw streams are available by rerunning the script. No symbol identity remapping or semantic relocation equivalence is claimed. In particular, missing/duplicate/wrong ordinal identity checks would require a separate unambiguous input-to-output mapping; they are not bypassed or represented as passing.

## Reproduction and verification

From the repository root, `python -B experiments/v4160-addrsig-linker-script-next/probe.py` and `python -B -O experiments/v4160-addrsig-linker-script-next/probe.py` completed all eight observations and exited **1** because the verdict remains incomplete. `python -B -m unittest discover -s experiments/v4160-addrsig-linker-script-next` and `python -B -O -m unittest discover -s experiments/v4160-addrsig-linker-script-next` pass seven tests. Each experiment run checks the documented links, types, symtab indices, byte lengths, entry counts, pairwise raw equality and strict record equality pattern; a changed observation fails closed rather than implying identity verification. Synthetic controls cover invalid links, changed bytes and records, truncated/overflow ULEB, command failure and path-free diagnostics, and the incomplete CLI process exit. These are observer tests, not proof of identity correctness. The script checks pinned inputs and tools before and after and withholds uncontrolled exception details. Redirect stdout only to a unique system-temporary location if retaining runtime output.

- clang: Android clang 18.0.2; SHA-256 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`
- lld: 18.0.2; SHA-256 `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`
- pinned parser: `2d2694fe76a4bf82c6e647b776fc47ffce17e4b064ad846bcd9ed5f9314dc529`
- manifest: `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`
- owner: `19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3`
- leaf: `e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff`
- BIN: `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`
