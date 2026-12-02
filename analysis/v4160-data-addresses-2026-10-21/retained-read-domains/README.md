# Retained original read-window bytes

**All 261 unrepresented original bytes in 17 intervals can be proposed as finite source-backed RO fragments.** They are the exact available-source difference of the admitted local read-byte sets, have no overlap with current code, and are not selected merely to provide an address symbol. This supports storage preservation at original model VAs; it does not prove a complete original C object, any physical read's safety, resident ABI, index lifetime, or the missing bytes outside the saved image. No native provider, canonical definition or UND reduction is produced here.

The fixed current receipt is `exports/v4160-callback-address-stage.json`: 660 allocations, 8,280 semantic RELA entries, 13 named UND, and 76,420 represented source bytes. Both current C/C++ objects and numeric witnesses are verified; every allocated non-RAM witness byte and section flag/VA is compared with the original 76,800-byte ID2966 image, SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, model `[8000,1AC00)`.

| Actual local reader | Exact byte-offset set | Source intersection | Existing RO | Unrepresented source | Outside original image |
|---|---:|---:|---:|---:|---:|
| `CF5A`, base `1A078`, LBU | 0..4095 | 2,952B | 2,691B | 261B / 17 intervals | 1,144B |
| `17844`, base `1AAE8`, LW | 0..1023, including all four bytes per fresh-U8 index | 280B | 194B | 86B / 6 intervals | 744B |
| `A158`, base `1AB48`, LHU | 0..511, including both bytes per fresh-U8 index | 184B | 143B | 41B / 3 intervals | 328B |

The two shorter source intersections and their missing-source ranges are subsets of the first reader's sets. They are not added again. All three source intersections contain zero current code bytes. Existing RO storage, including relative tables and the initializer, must remain single storage with its existing symbols/relocations unchanged.

The 4,096-byte set is established by actual local operands, not by taking an unexplained span. `CF0A` samples row `a4` as U8; `CF3E` shifts that unchanged row left four. `CF3A/CF40/CF44` computes the next packet low nibble. `CF7C` writes masked `a3`, modifying packet high bits, and does not mask indexed `a4`. A normal-entry local input witness for each `(row,column)` uses enable `2000BF38=1`, selector `2000BF3A=255`, countdown `2000BF3B=2`, row `2000BF39=0..255`, and nonaliasing packet low nibble `(column-1)&15`. The row==5 branch and other-row branch both preserve that low nibble before the increment. Scalar enumeration produces exactly every offset `16*row+column`, 0..4095. These are local architectural operand assignments, not evidence that every combination occurs on a physical device. No later mask or lifetime invariant is assumed.

The exact proposed source fragments are:

| Interval `[start,end)` | Bytes |
|---|---:|
| `1A088..1A0DC` | 84 |
| `1A452..1A454` | 2 |
| `1A476..1A478` | 2 |
| `1A4E2..1A4E4` | 2 |
| `1A606..1A608` | 2 |
| `1A611..1A614` | 3 |
| `1A61B..1A61C` | 1 |
| `1A627..1A628` | 1 |
| `1A62B..1A62C` | 1 |
| `1A636..1A680` | 74 |
| `1A6A1..1A6A4` | 3 |
| `1AAE8..1AB04` | 28 |
| `1AB32..1AB34` | 2 |
| `1AB37..1AB44` | 13 |
| `1AB46..1AB50` | 10 |
| `1AB58..1AB59` | 1 |
| `1ABE0..1AC00` | 32 |

Each interval's file offset, exact SHA256 and supporting reader intersection is in `report.json`. Even zero-valued bytes are admitted only through that read-window/source intersection, never by a padding inference. The original model VA must be retained; the proposal is not permission to change existing tables or their relocation semantics.

`1A638` remains excluded as an **independent** read-domain argument: `12036/1203A` materializes its base, `1205C` forms the pointer and `1205E` passes it through nominal slot `4003C`. The local caller does not dereference that source pointer; `a2=6` does not prove the callee's read width. Bytes at that address are nevertheless part of the independently established `1A078` read-byte window. This distinction also applies to other address-only identities inside the proposed fragments.

The report lists all 380 currently unrepresented source bytes, and the exact 119B outside this 261B proposal. Those remaining intervals are `8004..8038`, `81CA..81DE`, `8446..8448`, `8496..8498`, `851E..8520`, `18630..18638`, `19CA6..19CA8`, `19D66..19D68`, `19DD2..19DD4`, `19DE0..19DEC`, and `19DF9..19E08`. Their admission needs separate evidence; this audit makes no statement that they are padding or data.

Ten actual checker counterfixtures reject changed row scaling, AND destination, read width, table base, word-index scale, halfword width, an omitted available byte, an outside-source byte, code reclassification, and duplicate storage. Fresh r2 contexts are byte/width checked against the original and all critical reader PCs are confirmed to be boundaries in the current admitted code. The checker performs set/integer analysis only; it executes no firmware instructions.

Read-only replay from the workspace root:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-data-addresses-2026-10-21/retained-read-domains/check-retained.py --check
```

No network, target execution/emulation, hardware, native generation, ROOT or D modification occurs. The numeric witness is evidence of byte/address correspondence, not a BIN or OTA result.
