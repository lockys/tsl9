# R52 獨立原生與 table-expression 驗證

[單元 checker](audit_native.py) 使用本 worker 的 frozen exact copies 實際編譯 C11／C++17 RV32IMAC/Zicsr、`ld.lld -r --no-relax`。不執行或模擬目標。root CFG 語義由 peer 深查，本 worker 核完整 1888 code bytes、79 直接邊、6 I PC pairs 與兩張 RO table 的實際符號綁定。

## 單元與 RED

[GREEN 收據](unit-evidence.json) 兩語皆實際 exit0，8608B，SHA `a492b7a45e977628311a1dddd035a12d756e194b137a7892793ebcc9c86d2139`，1 public／70 UND／121 relocations／60B RO。code reviewer 分別驗證 JAL 的 rd／width／target／addend，以及 HI／LO register、own-HI anchor、addend；defined table target 明確是 readonly OBJECT(type1)，不假定所有 defined PC pair 都是 FUNC。

[實際 RED](red-evidence.json) 是父方 root RET-only＋原 offset literal tables，但保留完整 10B mode helper。兩語各 exit1，root1 body fail／15 table entries fail，mode PASS；1500B，SHA `0ba626c717e8393a2a10ef84f6efef4c9740a8f48dcf904bad00ce517cc623f3`，2 個 GP pair relocations／1 UND。checker 最初錯估 RED 為兩個 stub 的 assertion 已保留 [preimage](diagnostic-red-shape-preimage.py)、[實際錯誤與修正](diagnostic-red-shape-correction.json)、[先前 GREEN 收據](diagnostic-pre-red-shape-green.json)；只修正負向 fixture 的預期，沒有放寬 GREEN、改 native body 或偽造缺失 symbol。

## 每個 table ordinal 的表達式

[table reviewer](review_tables.py) 以實際 ELF type35 ADD32／type39 SUB32 證明每個 word：`literal + ADD(rootSection,localCaseOffset) - SUB(exactTableSection,tableBase)`。實際 literal 全是零；checker 仍把 literal 納入公式，未 mask／忽略它。每個 target 精確等於 root.value＋原 caseOffset，SUB 精確等於 table.value。15 ordinal、30 table relocations、RO flags／alignment、兩個 table HI/LO anchors，以及 table2 的三個 1515C slots 均通過。

兩語各額外執行 38 個 **host dict／bytes-only** negative probes：每個 ordinal 改錯 ADD case、刪除 SUB，再各表測錯 SUB base、錯 SUB section、writable flag 與非零 literal；全被拒絕。原 ELF 不改，沒有 target execution／CPU emulator。這只驗證 checker 能拒絕這些錯誤，不等於物理 table placement。

## 22 物件平台與 C544 alias

[平台 checker](audit_platform.py) 與 [完整收據](platform-evidence.json) 保存獨立實編：

| 語言 | bytes | SHA256 |
| --- | ---: | --- |
| C | 83692 | `7ea6c3dabdf9e35ed9cf822013749217458703031fda45d8c6c0ca24b960846a` |
| C++ | 83812 | `9e125db7a6ad0f24b46a6ff5d6b628ee42bff0e950d877413ec863eec3caf526` |

兩語與主方物件相符；42 public＋16 hidden／121 UND／736 relocations／413B RO。原 229 physical bodies、15 aliases、353B RO、vector82／62、IRQ／MEPC 都保留；新增 root＋mode 與一個 same-body alias 後為 231 physical／247 FUNC names。20 個舊 raw object SHA 不變，只有 TX alias container 改變。

`tsl9_internal_tx_apply_c544` 與既有 `tsl9_tx_apply_c544` 是 strong GLOBAL／FUNC／HIDDEN、同 section／value／size206／bytes；獨立重編 exact 舊 TX source，missing／present probes 兩語實際 exit1／0，沒有重複本體。舊 CAN consumer 到 14AF8 的 UND relocation 現在綁到真正 root definition。所有舊 relocation 保持；只有舊 root UND 轉 definition，額外121 relocation 來自本輪 module。

67 個新 direct callees 仍未重建，1051C 只作 opaque address carrier，角色未知。沒有新增 RAM／struct，也沒有 source allocation、ABI、物理 RAM／ROM、下游功能／車輛效果、stack／IRQ、final placement 或 BLE OTA 成功主張；這仍不是可燒錄 BIN。
