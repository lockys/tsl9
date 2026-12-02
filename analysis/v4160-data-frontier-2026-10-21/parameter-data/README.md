# Three parameter-sequence source contracts

The original local reader supports a conservative storage recovery: three **privately named reconstructed** `const uint16` arrays containing 17/17/53 little-endian words, in separate real RO sections. The exact87 word values are in `report.json`. All three original canonical names remain genuine UND; no alias, automatic binding, native module or D change is produced by this analysis.

| Original source interval, end exclusive | Words / bytes | SHA-256 |
| --- | --- | --- |
| `[0x1A430,0x1A452)` | 17 / 34 | `b8362e266e0517a6349f0921be32459ff445a9d4ed3e4b17475647301b2bb09a` |
| `[0x1A454,0x1A476)` | 17 / 34 | `e787c19e63a5c1bad3392ad9bf9fcd2d0da3a90cce8f0587a7cee02757de1885` |
| `[0x1A478,0x1A4E2)` | 53 / 106 | `d162035de541d9524d79208c7df67185cf13658988cd5362e5e4f31010705f04` |

These174 bytes derive from original read width, index scaling and selected limits, not spacing between canonical addresses. The three2B gaps at1A452..454,1A476..478 and1A4E2..4E4 are excluded. A future carrier must preserve each actual source word/byte and use original placement or an explicit source map. Alignment1 is acceptable as allocation metadata; each original VA is already at least2-aligned. Its new C array extent describes that reconstructed carrier, not a proved original C declaration, full source-object extent or lifetime domain.

## Original setter and consumer

The source is fixed ID2966 V4.1.60, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, base8000. EFAC/EFEE/EFF8 form the three pointers. EFB8/F004 write the selected pointer to2000BF88; EFBC/F008 select17 or53, and EFC6 writes the halfword limit at2000BF86. EFCE separately clears the counter at2000BF84. The stores are distinct instructions, not an observed atomic state transaction.

AtEE40/EE48, the original consumer samples U16 index and limit; EE54 branches on unsigned index<limit. EE7E then freshly loads the pointer, EE80 scales the sampled index by2, and EE86 reads a U16. EE8C/EE90 set a0=EE30, while a1/a3 are zero; EE94 passes the loaded value in a2 to9124. This establishes a sequence of numeric scheduling arguments. It does not establish user-facing product behavior or a timer unit.

The9124 body saves entry a2 into s3 at9192. At91D0..91E0 it computes the low32-bit product of current s3 and1000, then unsigned-divides by625. Equating that current s3 to entry a2 additionally requires preservation across the optional indirect call at91B4. The represented a1=0 branch eventually uses the pointer loaded from nominal40058 at922C; that resident call's implementation, ABI and units are not inferred from a candidate SDK. All87 retained U16 values are nonzero. Although their encoded bytes contain zeros, the source reader has no NUL scan or NUL-based termination; the limit/counter controls the local read.

## Conditional extent and state boundary

The34/34/106B local read domains hold when the sampled pointer and limit belong to the same selected sequence, the represented guarded path executes, memory is valid and relevant asynchronous aliases/context changes do not intervene. F0B0..F0C4 passes a0=2000BF84,a1=0,a2=12 through a pointer loaded from nominal40048. Numeric12 is an observed argument, not proof of memset,12B memory effects, state initialization or alias freedom. The consumer loads the pointer after sampling the limit; a state/lifetime proof cannot be replaced by table-looking bytes or candidate ROM semantics.

The report includes algebraic counterexamples: if a sampled limit were selected_limit+1, index=selected_limit passes the raw unsigned guard and reads the first2B beyond the proposed span. These are possible assignments demonstrating the required condition, not claims that the original program/hardware reaches them. They prevent treating the narrow conditional domains as unconditional canonical contracts.

## Current artifact and checks

Both actual current C/C++ objects and numeric witnesses are independently parsed using the previously sealed ELF reader, hash-pinned as a dependency. Receipt `version-literal-extension-e18f9d93ea074c468930b7192aeeb65d/verification.json` SHA-256 is `c90df8154b0b7bb514693128ac1a1968de54382c7cff40b675feddd5422780bf`:641 nonempty allocations,8107 RELA and30 true UND. Every represented non-RAM witness byte is rechecked against original source. Each of these three canonicals is still GLOBAL NOTYPE0 UND, has one actual HI materialization with its own LOW, and has no allocated source overlap.

Scanning all8107 represented references for direct controls/CALL/CALL_PLT and relative-ADD target operands finds only EE54→EE7E and EE98→EE68 in the bounded consumer region. There is no additional known guard-bypass target in that inventory. The22 known state-HI references are enumerated separately. This is not closure of arbitrary indirect entry, full-image aliasing, wider-memory effects or IRQ behavior.

The retained bounded r2 snapshots are source-byte verified. The replay checker does not invoke r2; independently decoded raw fields verify materializations, widths, limits, unsigned guard, pointer load, stride, source read and opaque-state argument. Eleven in-memory instruction mutations are rejected. No modified firmware is retained or executed.

Read-only byte-exact replay in the original workspace snapshot:

```powershell
python -B apk-analysis/tsl9-v4160-data-frontier-2026-10-21/parameter-data/check-parameters.py --check
```

The absolute script path also works from another working directory. `--check` rederives the source-bound report and verifies sealed hashes without writes. No producer/compiler invocation, target execution/emulation, network access, candidate substitution, native provider or hardware operation is part of this analysis.
