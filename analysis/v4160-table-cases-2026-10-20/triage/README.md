# 三個有限 dispatch 的 case CFG 與連結義務

固定 ID2966 原 BIN SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，76800B，VA base `8000`。權威基線是實際 `extension-21c482fa6a114710b2f38cb4d082fa10`：receipt SHA256 `f9ffe27c3a912b44695c093cf53bb1034db2850d02cb4f5ecea2cafd20f4e912`，220 allocated sections、1293 RELA；實際 C/C++ ET_REL 同 SHA256 `31c8aaffed8c0cbd0e5655edd8834b0786e5890f0b79d868e909c3881f375dd1`。已核allocation set／sizes／flags、所有舊code bytes及public symbol實際section身份。

沿用前輪兩表已證的6+7個unique target作13個入口，另追到並證明必要的nested dispatch。新code聯集是 **1968B／683條指令／3份physical storage**；所有新指令對回原bits及r2。21個instruction nodes被多root共用，僅配置一次。沒有舊storage重疊、invalid decode、budget cutoff或未續走的linear邊界。

| 新physical range（end exclusive） | bytes | 用途 |
|---|---:|---|
| `12B58..12B7A` | 34 | 第一表case；回到舊12B7A tail。 |
| `12B82..12BC8` | 70 | 第一表其餘case與共享tail；12BA8／12BC2沒有被舊bounded span截掉。 |
| `14D52..1549A` | 1864 | 第二表七case及已達nested八entry；包括原15364..153BA缺口。 |

這些是reachable physical unions，不是恢復的原始C函式extent。每個root的節點、分支、call、shared edge與實際raw/r2指令在 [triage.json](triage.json)；storage／table／public provider與外部義務在 [relationships.json](relationships.json)。

## 已達的 nested 1A6D4

第二表的14D5E路徑走到`15362`。完整原指令鏈：

```text
1534A  83475400  LBU a5,5(s0)
1534E  17570000  AUIPC a4,5
15352  13076738  ADDI a4,a4,902       ->1A6D4
15356  8983      C.SRLI a5,2
15358  9d8b      C.ANDI a5,7
1535A  8a07      C.SLLI a5,2
1535C  ba97      C.ADD a5,a4
1535E  9c43      C.LW a5,0(a5)
15360  ba97      C.ADD a5,a4
15362  8287      C.JR a5
```

所以index是`(u8[initial_s0+5] >>2)&7`，對所有256個u8值，域恰為0..7；該段沒有外部call或其他a5定義。read union為32B，target為`(base + raw_word) mod2^32`，JR清bit0。原八筆已對齊，並全部作新的CFG successor續走：

| index | raw word | target |
|---:|---|---|
| 0 | FFFFAC90 | 15364 |
| 1 | FFFFAC98 | 1536C |
| 2 | FFFFAC9C | 15370 |
| 3 | FFFFACC0 | 15394 |
| 4 | FFFFACE0 | 153B4 |
| 5 | FFFFACE0 | 153B4 |
| 6 | FFFFACE0 | 153B4 |
| 7 | FFFFACDC | 153B0 |

原`15364..153BA`86B均由此finite domain可達，不是補洞。續走後沒有剩餘未解的本地間接轉移。它新增一個direct call site `15376 -> CD4E`，callee本體仍為外部義務。

三表總88B，只是已證caller讀取視窗：`1A680`28B、`1A6B8`28B、`1A6D4`32B。保留原`__tsl9v4160_address_*`為NOTYPE size0地址view，另用有限OBJECT carrier描述觀察bytes，不宣告原完整object。22筆原word的語意都是`target - table_base`；任意搬移必須處理target與base的相對fixup，不能當無reloc常數。前兩表的guard／負例沿用已封存 [materialization proof](../../tsl9-v4160-direct-closure-2026-10-20/materialization-review/README.md)，其JSON hash有pin於本報告。

## 舊storage與外部控制邊界

第一表case回到舊`12B7A`，它在實際section `.text.tsl9v4160.direct_expansion_12b7a`，offset0、8B，原bytes `f240624405618280`。沒有public symbol。`relationships.json`提供`existing_code_views`完整契約：新NOTYPE size0符號指向此原section，不能用ABS alias或另加8B；boundary proof pin到舊root12B24的CFG，SHA256 `7426eb0c195c7f855997df6b07348ba4d0e189cfc92c5a7c10bbdbead1d27265`。其他已存在目標 `C6A8/128FE/12ABE/16DD4`有實際public section-backed provider，精確名稱與offset都已列出。

family選取範圍`12B24..12BC8`及`14D2E..154A6`是inventory政策，用來把明示向外control記成外部義務；不是原函式邊界證明。對linear fallthrough不使用此範圍硬切；它會繼續走或自然碰到真實舊storage。向外無link JUMP照原語意保存，不假設它返回，也不改成CALL。

共有57個尚未提供的向外direct-control target，及21個新direct-call sites（13個unique callees）；合併後69個新code target義務。另有一個向外jump到已存在C6A8，已使用舊provider身份，沒有重複計入新UND。這些callee／tail本體、是否返回及ABI均未證；本輪沒有沿它們跨全image遞迴捕獲，也沒有把它們隱藏成完整函式PASS。

新PCREL另有`15184/1523A -> 1069E`，其本地用途是傳值給callee，仍是未typed的address義務；不是因似code地址就生成provider。`1534E -> 1A6D4`則有上述直接read／computed-control證據。沒有擴張1AAE8或其他舊opaque範圍。

[inspect-cases.py](inspect-cases.py)是可重播的host靜態解析／worklist CFG工具，只載入既有decoder的function definitions；不是CPU stepper，不執行原指令。預設path固定本W快照，移交後如需重播必須明確調整輸入位置。它輸出兩個JSON並核對原hash、權威receipt／ELF、三表、所有683指令與r2 bytes，執行方式：

```powershell
python .\inspect-cases.py
```

本scope沒有產生native provider、ELF或BIN，沒有改experiment、D、publication或舊sealed scope。沒有網路、目標執行／模擬或硬體操作。結果不證原始C型別、完整功能、callback／IRQ ABI、硬體適用性或OTA安全。
