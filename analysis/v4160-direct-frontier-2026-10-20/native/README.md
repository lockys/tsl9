# ID2966 direct-frontier native component

Fixed original ID2966 V4.1.60 image SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, model base8000. This is exact captured RV32 instruction/RO storage compiled through C11/C++17 inline assembly with semantic relocation operands. It is not a high-level C decompilation, inferred C ABI, complete original-function reconstruction or executable firmware. No network, target execution/emulation, hardware or BIN generation.

| Evidence input | New captured storage |
|---|---:|
|84 actual non-ROM direct-UND identities,143 source-RELA sites |2992B code /84 fragments|
|Necessary no-link-tail bodies10022,F47E,F9A4 |16+82+72=170B code|
|New mixed1805A preliminary body94B + independently proved case delta56B |150B code, coalesced actual visited union|
|Six-word1AB04 finite relative table |24B RO|
|Conditional source-copy windows19CA8/19D08/19D68 |96+94+106=296B RO|

Total3312B code +320B RO,92 allocation sections (88code+4RO). Actual GLOBAL definitions:88FUNC,4OBJECT,7NOTYPE. Original main mixed identities1552A/EDF2 and newly established mixed1805A keep canonical NOTYPE0 names with separate captured_body FUNC helpers; four finite RO address identities likewise remain NOTYPE0 next to independently named storage OBJECTs. FUNC sizes describe entry through the actual physical fragment end, not proved full original C functions.

491 actual RELA:229 controls (87JAL,43branch,38compressed jump,61compressed branch),125 normal AUIPC own-LOW pairs (84I/41S),6ADD32+6SUB32. All original code bytes, all literal carrier initial bytes and every semantic encoded target are checked. Each relative word begins at0 and owns exactly one ADD32(target) and one SUB32(base); resulting six words match the original source. An extra cancelling same-site ADD/SUB pair leaves every final byte unchanged and is still rejected by the exact normalized Counter.

No arbitrary4K graph cutoff was used. Main conditional and linear successors are followed in-image; the explicit no-link frontier is tied to actual next requested-entry/storage boundaries and every outgoing target is accounted for by an actual old provider, another main root or separately validated necessary tail body. Full original function boundaries and ABI remain unknown. Main84 selection is immutable; separate followups and finite delta do not silently change that selection.

1805A..180F0 is150B of individually visited instructions: the preliminary14B local gap and42B subsequent cases were supplied by the independent guarded finite proof, never zero-filled by span. All six table indices are current LBU2000C926 values checked unsigned<=5 at18072 before the table access. Targets18090/180C6/180D4/180E2 are actual instruction boundaries;1809E is shared once. The complete visited union is contiguous, so this module needs no cross-section fallthrough contract. Arbitrary relocation safety is not claimed.

F47E/F9A4 end at true jumps to existing13D48. The existing140B .text.tsl9v4160.direct_expansion_13d48 section has source SHA32ef96a7aaa9a7a8d64bc93b5589b3dda7713a3b4d6cb4cb8129a9e02e4d1d23 and GLOBAL FUNC __tsl9v4160_call_13d48,type2,size140,section value0. Its17 complete existing RELA remain in the old module; no old bytes or relocations are emitted again. required_existing_code_storage pins the actual baseline receipt/object and checks bytes/flags/provider/full-RELA count and true new→old control edges. No dummy dependency or ABS body supplies it. Old453 allocations and prior codeviews12B7A/FD6A remain parent-composite obligations.

The296B source windows are observed-byte carriers justified by a conditional static read-domain proof for the existing19BF0 copy helper. Conditions explicitly include the actual caller SP destination expression,32<=D and no32-bit arithmetic wrap, normal entry/original code and no corruption. Physical RAM validity and original ABI are not proved. All destination alignment cases are analyzed by the proof. The19D66..19D68 two-byte gap is not allocated; neither object extent nor content beyond each96/94/106B window is inferred. The three carrier first-byte mutations are rejected by the same actual-ELF inspector.

Remaining new indirect sites:8E86 uses a function pointer loaded from numeric ROM40058; F498 calls input a5. No ROM body, resident SDK contract, target address or callback ABI is supplied. The finite1808E domain does not resolve1AAE8 first-index lifecycle/unknown writers/missing744B, and1AB58 base remains UND because observed+1..7 reads do not justify its unobserved byte0. No8B substitute or ABS/one-past carrier is introduced.

Standalone44 UND identities at44 distinct VAs remain genuine unresolved symbols. They include34 existing providers, one existing RAM NOTYPE view, the true35160B RAM carrier, two new direct calleesF666/9AE4, prior opaqueEE30 and five new address-only references1A430/1A454/1A478/F4D0/F578. This module allocates no RAM, gives no runtime values and does not claim whole-program closure. Parent-provider references are intentionally unresolved standalone.

C11 and C++17 actual object SHA match. Strict final link rejects all44 unresolved names and emits no ELF. ADDRESS-WITNESS-ONLY links bind original numbers only for source-byte verification and are not providers or firmware. Final witness output sections are ordered by originalVA to avoid ELF file-range collisions when higher relative tables and lower literal windows are both present; no originalVA, captured bytes, symbol role or relocation gate was changed.

Each language mode rejects22 actual counterfixtures through the same inspector: missing/wrong control and PCREL_LOW operands; absent/wrong SUB and ADD/SUB addends; cancelling extra ADD/SUB pair; nonzero/double-encoded relative words; an actual captured FUNC with only SHN_ABS changed; all seven NOTYPE views changed only to FUNC; missing-callee numeric ABS masquerade; extra zero-gap storage; and three conditional literal first-byte mutations. Every reported path/hash and mutated symbol is reopened and verified. This distinguishes actual ELF rejection from a metadata-only claim.

Final audit receipt `C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea\apk-analysis\tsl9-v4160-direct-frontier-2026-10-20\native\build\f6a8f4f959354f0894700a8a08d53251\verification.json`, SHA `36c7c1a1f2e43498d33c5208282428854f39009ac6720ea34fe4f90c9d3075a4`. Earlier successful/failed draft build directories are retained; only this receipt is final.

Recompute offline in this native folder: `python prepare-proof.py`; `python generate-direct-frontier.py`; `python audit-direct-frontier.py`. Pinned independent triage/dispatch/source-copy evidence must match. Never edit prior sealed scopes, ROOT experiment, D or publication checkout when recomputing this component.

Frozen core pins:

- `src/direct_frontier_native.c` SHA `d61866ecc925ee8fccdab17d9df72d59562a089f0555f2e29b896594d008cc8a`
- `src/direct_frontier_native.h` SHA `261e75085a11ce0709581478af32603bdb658a5702af8a72111266227aee40d7`
- `plan.json` SHA `e782244f685dfed109f5c01ac63db6b16d4a34bc7b4d53c63070313859da2194`
- `cfg-proof.json` SHA `a92f23fa8d64fd4feb7ff81a389519dc28427ae4c13b1ae46534c888911e3e11`
