# 105c4 split comparison contract (unapproved)

This is a **memory-only synthetic contract**, not a replacement or exception for `scripts/verify-curated-source.py`. The current script is read as pinned bytes, never imported or executed: `command` selects origin or curated per unit; `facts` collects functions, allocated sections/bytes, relocations, UND and global ABS; `audit` requires exact pair equality in both C and C++. The split fails that ordinary per-unit rule. Formal source, manifests, original and candidate are read-only local SHA-256 snapshots, not independent authentication; snapshots and repeated reads cannot eliminate races.

The candidate model requires exactly one removed origin target section, an external pure-C standalone leaf whose sole allocated section equals both raw reference and linked bytes, unchanged remaining allocated sections and complete canonical symbols/relocations, with only the explicit target global definition-to-undefined transition. No extra provider or alias is admitted. Input provenance, matching compilation flags, and three distinct bounded paths are mandatory. Canonical tuples and byte arrays are **synthetic inputs**, not verified ELF facts; real implementations must establish trustworthy provenance, pure-C source and include closure, compiler and full per-mode flags, complete ELF symbols (including mapping/local symbols), relocation identities, raw and linked bytes, and unique resolved paths. Section metadata, all other ELF state and complete link semantics also need explicit proof. A caller-supplied boolean is not evidence. There is no actual symbol/relocation proof here; existing fresh observations report non-target symbol differences. `approved` and global `passed` are always false even if synthetic criteria pass. No formal guard is relaxed.

The fixed incoming relocation tuples model the two R_RISCV_PCREL_HI20 sites in the earlier `experiments/tsl9-feature-state-records/build/native-v1/cpp/read.log`: `.text.tsl9_feature_external_10944+0x8` and `.text.tsl9_feature_state_records_block_10bde+0x6` (type 23, zero addend). Both origin and curated must contain exactly these target relocations, including multiplicity; equality between them alone is insufficient. This reference does not authenticate caller-supplied facts.

Tests use fixed hand-written expected outcomes, and separately mutate actual read-only snapshot inputs; no generated expected data is the sole guard. These tests do not establish a real split or toolchain correctness. Run:

```
python -B -m unittest discover -s experiments/v4160-105c4-split-guard-contract-turn4 -v
python -B -O -m unittest discover -s experiments/v4160-105c4-split-guard-contract-turn4 -v
python -B experiments/v4160-105c4-split-guard-contract-turn4/check.py
python -B -O experiments/v4160-105c4-split-guard-contract-turn4/check.py
```

The diagnostic commands intentionally exit 1. No compiler, linker, original formal scripts, target or hardware is executed.
