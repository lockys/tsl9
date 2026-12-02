# 10402 ET_REL bounded offline proof

`probe.py` snapshots source-prep once, checks the SHA-256 used by `v4160-nine-leaf-10402-link-minimal`, parses its AST and literal-evaluates the unique `LEAF` assignment; source-prep is **not executed**. The 508-byte leaf has its own pin. It is written only into a temporary directory and compiled, not linked or executed, by the same NDK clang RV32 C11/C++17 policy as the linked experiment. Nonempty compiler stdout/stderr, nonzero exit, or 120-second timeout fails closed. Override the tool directory with `--ndk-bin PATH`.

The independent ELF32 little-endian parser checks bounds before accessing headers, every file-backed section, names, symbols and relocations; it does not rely on readelf or an object hash. It requires a unique target section and symtab (no dynsym), the exact complete section bytes, metadata, symbol identities, relocation ownership/link and all four relocation entries including null symbol and addends. These are bounded checks, not a general ELF validator or compiler provenance proof.

The isolated source contains only the target entry, and this experiment concerns that leaf rather than the earlier multi-leaf aggregate. Accordingly, it applies the stricter **local policy** that no other STT_FUNC, local, global or weak, may target the leaf section at all. An alternate name overlapping the leaf is a suspicious alias; this stronger section-wide exclusion also rejects non-overlapping functions. It is not a general ELF rule and does not establish global caller or ABI correctness. The target's file offset must meet its required two-byte `sh_addralign`; its complete file span must also fit both ELF32 and the file. The symtab's address, flags and alignment are not independently constrained; these bounded checks are not complete ELF validation.

The ELF ABI policy independently requires `e_flags == 1` (RVC, soft-float ILP32; no RVE, TSO, or unknown bits), matching `rv32imac`. Every symbol is checked against the local/nonlocal `sh_info` boundary, supported bindings/types and section indices; section symbols must be local, unnamed, zero-valued and reference a real section, with at most one for the target. RELA requires `SHF_INFO_LINK`, zero address, four-byte alignment and aligned file offset. File-backed spans are checked for 32-bit overflow and file bounds.

Mutation coverage is not exhaustive: individual truncation error messages are not independently mutation-tested here. For each fresh C11 and C++17 object, `test_probe.py` repurposes an unreferenced local symbol in memory into a valid target STT_SECTION and first verifies that audit accepts it. It then independently mutates name, value, size and section index (undefined and reserved), and repurposes a second unreferenced local to test a duplicate target STT_SECTION, checking the exact guards. Symbol indices and the local boundary remain unchanged. The test fails if two suitable local symbols are unavailable rather than silently skipping coverage. `test_mutations.py` and `audit.py` are not present in this experiment directory; the available mutation suite is `test_probe.py`.

The expected operands are independent of these new objects: `v4160-10402-pure-c` records the non-PIC no-relax linked bytes `37450020035505058280`, and its object policy specifies HI20/LO12_I and RELAX at offsets 0/4 with zero addends. Before resolution the LUI immediate is zero: `37050000 03550500 8280` (LUI a0,0; LHU a0,0(a0); C.RET). RISC-V relocation types are 26, 27 and 51; HI20 and LO12_I reference the unique hidden undefined witness, RELAX references symbol 0. No freshly emitted object is used as its own expected-value oracle.

Replay from repo root:

```text
python -B experiments/v4160-nine-leaf-10402-etrel-proof/probe.py
python -O -B experiments/v4160-nine-leaf-10402-etrel-proof/probe.py
python -B experiments/v4160-nine-leaf-10402-etrel-proof/test_probe.py
python -O -B experiments/v4160-nine-leaf-10402-etrel-proof/test_probe.py
```

Both probes deliberately exit 1 with `passed: false` even if `bounded_etrel_passed: true`. Tests independently compile fresh real C and C++ objects and mutate them in memory, checking exact rejection messages, without an object pin. They turn a harmless local file symbol into an alternate-name function covering the leaf (and also exercise global and weak variants), and mutate the leaf offset for alignment and bounds. No target execution, aggregate integration, caller behavior, runtime or hardware claims are made. The local compiler, Python and filesystem remain trusted inputs; temporary artifacts are deleted.
