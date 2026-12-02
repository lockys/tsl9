# Five literal identities, three open data contracts

**Five new real RO OBJECTs totaling 40 bytes are justified for original data storage/address identity.** They follow the same evidence boundary as the already-integrated `1AB1C` version literal: exact original printable prefix, an observed NUL, a matching original caller count, original materialization/use, and no existing storage overlap. This is not proof of a resident callee's maximum read, the recovered original C object boundary, or an original resident signature.

The initial local-read-only screen was narrower than that accepted storage/identity boundary. This review explicitly separates those claims. It does not create native code or modify ROOT/D. Current actual C/C++ artifacts still have 641 allocations, 8107 relocations and 30 true UND symbols; the proposed change has not been integrated by this scope.

## Proposed batch

| Original VA | Original HI / own LOW | Original a2 observation | NUL offset | Proposed OBJECT bytes |
|---|---|---:|---:|---:|
| 1A608 | 11EEC / 11EF0 | 8 | 8 | 9 |
| 1A614 | 11FE0 / 11FE4 | 6 | 6 | 7 |
| 1A61C | 120B2 / 120B6 | 10 | 10 | 11 |
| 1A628 | 1211C / 12120 | 2 | 2 | 3 |
| 1A62C | 12130 / 12134 | 9 | 9 | 10 |

The five exact NUL-inclusive arrays contain 40 unique original bytes. Their gaps are not allocated or filled. None overlaps the existing 641 real allocations. The proposed canonical names are the **actual** existing `__tsl9v4160_conditional_address_<VA>` symbols, including `conditional_`; no replacement naming or duplicate alias is proposed.

Each original HI/LOW forms **a0**, not a1. Immediately before it, a1 is copied from s5 and a2 receives the stated immediate. The callee pointer is loaded from s6+60; the shown normal local path initializes s6 to `40000` at `11D62`, giving nominal slot `4003C`. Later execution remains conditional on the original live-register/callee preservation behavior. The observed use is the same comparison-like pointer/count shape as the version literal, with the literal on the other input side. No candidate ROM prototype or implementation is needed to establish these small original data identities.

`review.json` supplies each VA, NUL-inclusive byte count, source file offset, exact SHA-256, required GLOBAL STT_OBJECT/default visibility/own-section-offset-zero metadata, and a suggested RO section name. Data bytes can be read from the pinned original firmware. These are concrete byte-array objects, not numerical ABS definitions or size-zero aliases. Their terminating NULs are observed source data; this does not claim the original resident reads a terminator.

The immediate a2 values are **caller observations**, not independently established maximum callee read lengths. The NUL-inclusive arrays are a justified reconstructed representation of those original literals; adjacent bytes may belong to a larger original pool/object. The full original C object remains unknown.

## Three obligations remain open

`1A638` is materialized into s8 at `12036/1203A`. The original local loop initializes i=0, reads a fresh unsigned byte at `12046` from `GP+332+i`, computes `1A638 + 6*(2*i+byte)`, and passes that pointer in a1 at **1205E**. `1205C` is the final ADD, not the call. With i=0..3 and the fresh sample's full u8 domain, the conservative pointer starts are 262 values with offsets 0..1566 in steps of six. The maximum start is `1AC56`, beyond the saved image end `1AC00`. Even the first iteration can reach `1AC32`. These are pointer values, not observed outside-image memory reads.

The caller places six in a2, but no original local load from that derived literal pointer establishes a six-byte read. The sample is cleared only at `1209C`, after the opaque call; that store cannot bound the first sample. The pointer envelope must not be converted into a contiguous captured read extent or a synthetic padded object. Later-loop register preservation, arbitrary aliases and real resident behavior remain open.

`1A668` and `1A674` are simultaneously formed into **a1 and a2**, respectively, then passed at `12382` to the pointer loaded from numeric slot `401B0`. Here a2 is itself a pointer, not a length. There is no local literal load or independently supported finite object extent. Both canonical obligations remain open. The apparent adjacency of those addresses is not a sizing rule.

## Current actual verification and negative cases

The checker independently verifies all eight canonical symbols as current NOTYPE UND, their actual HI23/own-LOW24 references, original register/immediate fields, and the corresponding original caller bytes in both actual ET_REL and original-VA witness files. Fresh read-only r2 disassembly supplies the bounded source contexts. For `1A638`, raw LBU, SLLI, ADD, MUL and constant fields are checked directly; no opaque function is executed or simulated.

All **80** tested host counterfixtures are rejected: 55 wrong proposal-metadata/identity assertions and 25 mutated raw source snapshots. They cover NOTYPE/FUNC in place of a real OBJECT, omitted/extra terminator byte, offset/ABS/flags/visibility/NOBITS/wrong-byte identity, invented resident read closure, and changed HI/LOW/count/NUL fields. These are explicitly host proposal/source-parsing tests, not compiler-generated native ELF fixtures or target executions.

## Requirements for a later real stage

- Add five own-section read-only PROGBITS/align-one GLOBAL OBJECTs at the original VAs, sizes 9/7/11/3/10, exact original bytes and default visibility. No ABS or existing-section alias substitutes for the new storage.
- Preserve all old 641 sections/bytes/flags/addresses, global/local identities and 8107 semantic relocations. Add no code, RAM views or new relocations.
- Expect 646 allocations and 25 remaining UND **only after** actual C/C++ stage verification resolves exactly the five stated conditional-address names. This report leaves the current 30 unchanged.
- Keep `conditional_address_1a638`, `conditional_address_1a668` and `conditional_address_1a674` unresolved. Preserve original ROM/callback/physical obligations. Do not convert the new data identity providers into a claim that original resident reads or ABI are closed.

```powershell
python apk-analysis/tsl9-v4160-data-frontier-2026-10-21/conditional-data/inspect-data.py --check
```

The command rederives the report, verifies the local seal and makes no writes. This scope stops after the bounded batch proposal; it performs no network, target execution/emulation, hardware access, native build or D/ROOT modification.
