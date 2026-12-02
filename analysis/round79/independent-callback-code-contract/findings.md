# R79 independent callback original-code contract

This is a sealed finite static proposal, not a native implementation or hardware/ROM ABI proof. No target execution, emulation, network, original BIN payload capture, new opaque/identity/BOOT/ROM selection, product mutation, or old-seal mutation occurred. Only the retained canonical instruction metadata, current R78 ELF metadata, its already-admitted 96 table bytes, and retained layout/source metadata were processed.

## Corrected finite result

The 8 descriptor roots require 41 missing emission entries, 3323 unique instructions and 9868 source bytes in 23 continuous intervals. Emission entries are overlapping views and aliases, not 41 separate source objects. Existing 618 body identities are represented by 615 coalesced executable sections and 707 FUNC names. Every proposed instruction was checked against actual ELF code-section coverage; overlap with old native code is zero.

The initial metadata-only estimate38/9172 omitted three existing providers because it relied on a partial baseline body-array traversal. Actual ELF inspection corrected this before any seal or product emission: reuse9312(74B),9298(56B),926E(42B). Then the second guarded table added532 unique bytes; four independently proved scheduled callbacks and direct callee9DC0 added336. Phase1 and phase2 proposals/checks remain as preimages.

Historical initial admission remains explicit: 27 entry views/8136 bytes of canonical code_rows were emitted, within32/8192. The later SCOPE finite admission authorizes41/9868/3323/23; this checker does not retrospectively relabel the historical selection or capture extra BIN slices. Parent performs the separately admitted capture/port.

## Eight actual descriptor entry points

| Entry | CFG source interval(s), half open | Unique bytes |
|---|---|---:|
| 0x8778 | 0x8778..0x87c4 | 76 |
| 0x8a3c | 0x8a3c..0x8b2e | 242 |
| 0x8b2e | 0x8b2e..0x8cfa | 460 |
| 0x10ab0 | 0x10ab0..0x10ab2 | 2 |
| 0x10ab2 | 0x10ab2..0x10af6 | 68 |
| 0x10baa | 0x10baa..0x10bac | 2 |
| 0x10bac | 0x10bac..0x10bdc | 48 |
| 0x113c0 | 0x113c0..0x11844 | 1156 |

## Full deduplicated code allocation proposal

| Source interval, half open | Bytes | Retained canonical bytes SHA-256 |
|---|---:|---|
| 0x8778..0x87c4 | 76 | e555425909a1696ebddfcb8eb0646a3b96171480588a713269de03c52b3e94c1 |
| 0x8a3c..0x8cfa | 702 | 20b4584f16b9c8322c7fb7071549d575a43c7bf5d522d2b3b7257e24d1ccc41a |
| 0x8e12..0x8e64 | 82 | 9c64d95787bb10fb728361f4306b6ef2d59ed0827f2dc1c928af9e9963ff9c12 |
| 0x92d0..0x9312 | 66 | c19b58d87b924322e65d42159a5be6e0aa69a480f0516562e199a73527578869 |
| 0x9ae0..0x9b14 | 52 | 85d747993527c12868735e2488feb2d97dd71505c694581125cec6a53e744e6a |
| 0x9bac..0x9d76 | 458 | 3ed293c33a823d9792f7365425682f941557872d70726cfc73bd92f4fc8ff2d9 |
| 0x9dc0..0x9e0a | 74 | 6312ab84bc20fd7c8e0114504bb7cf0e3ec72b2b860ed886d56eb4ae150f93c5 |
| 0x10ab0..0x10af6 | 70 | 7b00f021fe1aafc739929dcf5832298bfa301ce887d11bab13289ea04b73832a |
| 0x10b5c..0x10bdc | 128 | d9ffb9307c53a733a034e1164cc96319e508fef4e720101467453e327fa34be3 |
| 0x10f74..0x111d2 | 606 | 92fcf7aed9ad83e75ffece82dfd80a45c9dfde6a4ba481b28fe900b78f4f6637 |
| 0x1135e..0x11844 | 1254 | 5e5be080a6d7db5181da328e64381e52af21a1b6c55117228336d56f80a358c2 |
| 0x124d0..0x12780 | 688 | 46b4faa13eeac5f56d05fd4ff229f610a0d2c3696718fd368b0376390e6dfd43 |
| 0x128ba..0x128ec | 50 | 06d978893016759da5eadf64b9f56cc543e8c329569957367246d8a8b0ea888e |
| 0x13124..0x13156 | 50 | 2905f59a7f6ca80f1e2be0aa5cc2d1d41ec8bd21b2b786402aa2ef9fb14a5597 |
| 0x13474..0x135d4 | 352 | c5c9f78e0d75e52305b360f2eeb104b07723448838ba6d02a1cf2eed0c05c356 |
| 0x139ba..0x139e6 | 44 | 031c6e50a350a42767e048ea616cac948975faf47c2815c3ef01ecb846f1a310 |
| 0x13be8..0x13cac | 196 | 2bde2b2c52c8ef16fcaf86f253ecd1cbd56d94cecc3ceab9a100dc583868e536 |
| 0x13d4a..0x14a54 | 3338 | 8fc1654deea141c348ea9008aee1f387cc09b59584608b602e99a6bda92c5de0 |
| 0x14a92..0x14af8 | 102 | 279d2140a4b0f65942549e7a3789a5f9ff011f8e447469a96a29f020f9ed43a2 |
| 0x1532c..0x15378 | 76 | b9aae39757ceddc830a5067c35da935a68dc126f2e56b71662b84d8b23fe8c5a |
| 0x1611e..0x1651a | 1020 | 6023ba9f48580b4e2b67eb706dbe6e4252faf967d5c386d23708e415572c974e |
| 0x169e6..0x16a38 | 82 | 2d3f455cce8a30598d3fbad20c1a7ba3e65723b743d43e071e446fcb1a6c2dec |
| 0x1822c..0x1835a | 302 | 2c2bed41b862d1e21d03b1e3a3c1e78eee2a9a8a0cd83324e11b7117ccb5162d |

The graph does not infer ends from next symbols. It follows both conditional edges, direct jumps, call fallthroughs, returns and both guarded switches. Code absent from a root view is not filled merely to reach a nearby symbol. Shared source bytes are emitted once; entry labels preserve original locations. In particular110CE is a real20B shared ROM-tail view, while9DFA is an interior entry inside the source union9DC0..9E0A. Exact overlap intervals for9BAC/13D7A/13D92/13E20 and110E2/124D0/110CE are in proposal.json.

## Guarded switches, already admitted data

| Jump PC | Guard | Table | SHA-256 | Targets in index order |
|---|---|---|---|---|
| 0x113ea | unsigned message byte2 <=16; else11842 ret | 0x1a1e0..0x1a224 | 212084b05835b276cce23583c9ff32fb7054ca7645c73e6df9027ad3b817960e | 0x1170a, 0x11696, 0x11672, 0x11672, 0x11672, 0x116c8, 0x117c4, 0x11672, 0x11672, 0x11672, 0x11672, 0x11672, 0x11672, 0x113ec, 0x11672, 0x11672, 0x11688 |
| 0x12568 | index=(payload[0]-1)&255; index<=6; else1277E ret | 0x1a224..0x1a240 | 9aa83f9d15f8480fc2d7dc3ba82648395af78aa7597f51db924cca8d12becd49 | 0x1256a, 0x12594, 0x1274c, 0x125ac, 0x125c0, 0x1274c, 0x12670 |

The tables are read from actual R78 memory ELF .tsl9_ro_0001a18c at offsets0x54/0x98, not fresh original data. Their24 relative words require48 semantic ADD32/SUB32 relocations into genuine native code while preserving resolved original bytes. The original97B fragment1A1DF..1A240 can remain one physical union:1B prefix+68B table+28B table; no duplicate table allocation or raw-PC missing-code substitute.

## Dependency and ABI limits

All 101 AUIPC pairs are explicitly paired; zero unpaired AUIPC and zero missing canonical instruction PCs. All direct calls identify either the exact existing section/FUNC/offset or a proposed new native target. PC-relative RAM references resolve against the existing35152B .tsl9_runtime_ram span at0x20004000; this proves retained allocation coverage, not subobject extent or hardware RAM validity. Existing LOCAL926E may need a section-relative external alias; its old symbol/body must remain unchanged.

Both application computed jumps were classified as guarded tables. The remaining 74 unique indirect calls/tails resolve by backward register definitions to resident-ROM slot pointer loads, including12 tail sites. No ROM slot value was read, no runtime target or resident ABI is proved, and no C function prototype is invented. Preserve original argument registers, stack/saved-register behavior and tail-call semantics in an eventual C/C++ inline-assembly lift. Detailed load/base source PCs and slot addresses are in indirect_sites.

Scheduled pointers8E12/9DFA/13D4A/13D9C were admitted as code roots only after independent consumer proof:9102 stores callback a0 atslot+4/context a3 at+8;8FF8 loads and9036 calls it, while908E uses13D9C as cancellation identity. Their instruction CFG and concrete direct dependencies are included here; consumer proof ownership remains independent-extra-pointer-contract.

The only unresolved original readonly address in this finite code cohort is19A6C atsourcePC15358. This checker did not read it. The parent separately admits12B only under the independently stated ordinary valid/nonwrapping-stack copier premise; arbitrary low SP underflow is not a12B proof. Every other new opaque/ROM/BOOT/identity payload remains unselected.

Finite direct and scheduled application-code references are accounted for in the selected graph. This does not establish the complete app, physical MCU/PCB, resident ROM identity/callability, root image, IRQ/stack, final VMA/LMA, provisioning or OTA. R79 remains progress toward the original hardware image.

## Source identities and rerun

Canonical source: runtime-linear-disassembly.json SHA-25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8. Current R78 known-memory.o SHA-256f5c67b279c0f81cd23e0427d32d43c50c86841d8b9edcea54ffcd04c3bd3c1c8. Other pinned input hashes and all source-PC evidence are in proposal.json. Original runtime identity32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc/load-base0x8000 is retained provenance; this task did not reread the original BIN.

`node check-proposal.cjs` is a host-only metadata checker. Its PASS means the fixed-source finite proposal checks passed, not target execution, ABI or hardware success. seal.json hashes the emitted files and pinned inputs; scope-preimage.md retains the exact admission text used at sealing.
