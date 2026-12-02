# Independent 22-image structural cohort review

The 22 archived images support cross-version structural comparison, but **do not supply same-version replacement evidence for ID2581's missing 272 bytes**. They can guide function matching for a C/C++ reconstruction; neither shared bytes nor a high similarity score recovers C/C++ source types, proves behavior or establishes product applicability.

`review-cohort.py` completed successfully. It independently checks every decoded image's size/SHA256 against the actual 22-option archive receipt, verifies the returned FirmwareID set, inventories each first JAL and CH32 marker, and computes all 231 pairwise structural comparisons. It writes `cohort-inventory.json` and `missing-domain-review.json` in this directory. Only host byte processing occurs; there is no network, target execution, emulation, firmware modification or byte substitution.

## Inventory and entry observations

All 22 payload hashes differ. Sizes remain 16×76800, 4×12288 and 2×77824 bytes. Every first 32-bit instruction decodes as RISC-V `JAL x0` with a target inside its own file. Every image contains exactly one `CH32V20x_BLE_LIB_V1.3` marker. The inventory records SHA256, size, signed JAL displacement/target **file offset**, marker offset and original option slot/hash for every image. These are file observations; a physical load address or particular product model is not inferred from them.

Selected observations, using decimal file offsets:

| FirmwareID | Returned label | Bytes | First JAL target | CH32 marker |
|---|---|---:|---:|---:|
| 2580 | V1.0.00 | 12288 | 7128 | 11880 |
| 2581 | V4.1.00 | 76800 | 66558 | 75680 |
| 2590 | V4.1.00 | 76800 | 66618 | 75740 |
| 2869 | V4.1.20 | 76800 | 67108 | 76436 |
| 2873 | V4.1.20 | 77824 | 67288 | 76616 |
| 2914 | V4.1.20 | 77824 | 67360 | 76688 |
| 2963 | V4.1.50 | 76800 | 67244 | 76572 |
| 2966 | V4.1.60 | 76800 | 67242 | 76572 |

The previously established old Runtime is exactly ID2581 and old BOOT exactly ID2580. This review preserves those identities; it does not transfer their hardware assumptions to other IDs.

## Exact comparison method

Each image is represented by a **set of exact 32-byte strings**, beginning at file offsets 0,2,4,... . Any window intersecting a maximal run of at least 32 `00` bytes or at least 32 `FF` bytes is excluded. Remaining separated regions are not concatenated, and repeated windows count once. These excluded runs are heuristic fill-like data, not semantically proven padding. No approximation or digest collision assumption is used for shingle equality: Python compares the actual 32-byte strings.

For sets A/B, Jaccard is `|A∩B| / |A∪B|`; smaller-set containment is `|A∩B| / min(|A|,|B|)`. The JSON records the exact numerator, denominator, excluded runs and distinct counts, so results can be recomputed. Scores describe shared byte structure only. Relocated references can lower scores while behavior remains similar; a shared library can raise scores across unrelated application features. No score is semantic equivalence, ancestry, model attribution or replacement authorization.

Examples:

- ID2349 / ID2492: Jaccard 0.979740, the highest pair; hashes still differ.
- ID2966 / ID2963: Jaccard 0.587165; each is the other's closest structural neighbor.
- ID2581 / ID2590: Jaccard 0.493805; ID2590 is the old Runtime's closest structural neighbor.
- ID2873 / ID2914: Jaccard 0.351018, despite equal sizes and the same returned version label.

These relationships can prioritize independent function/reference matching. They cannot justify replacing source functions or data windows before function boundaries, references, instruction semantics and target addresses are corroborated.

## Missing-domain question

Under the **existing assumed base 0x8000** model, ID2581's 76800 bytes stop at `0x1AC00`. The requested raw read domain `[0x19D10,0x1AD10)` is 4096 bytes: only 3824 are present and 272 are outside the source image. This address-model calculation is kept separate from physical hardware proof.

IDs2873 and2914 have 77824 bytes, enough to contain a 4096-byte window at those same numeric offsets **if** the same address model and object placement applied. Neither premise is established. Both returned labels are V4.1.20, while ID2581 is V4.1.00; complete original product labels are unavailable. More decisively, their corresponding already-known 3824-byte windows disagree with ID2581 by **3003 bytes and 2970 bytes**, respectively. Their two prospective 272-byte tail hashes also differ from each other. Whole-prefix byte differences and shifted marker/JAL locations further show that equal offsets are not evidence of an unchanged layout; these differences alone do not prove semantic behavior changes.

All four returned options labeled V4.1.00 (2527,2581,2590,2601) are only 76800 bytes. Within the closed 22-option corpus, there is no same-label larger image supplying that original tail. Matching a returned label would still not establish product or object identity.

Therefore these larger captures provide **other-version bytes**, not evidence for the original image's missing bytes. No tail was borrowed, no original 4096-byte object provider was declared complete, and no ROM or source-external data was synthesized. A different-version 272-byte slice cannot close the original strict obligation. `same_version_replacement_proved=false`, `target_ready=false`, `ota_verified=false`.
