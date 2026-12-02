# R53 C/C++ 共用分派支援

目標仍是原藍牙 OTA 可寫入原硬體的 C/C++ BIN。本輪將 8 個共用支援函式重建成 [原生來源](../../experiments/tsl9-contract-model/src/target_dispatch_control.c) 並整合至原有執行層。尚未完成 final link，沒有可燒錄 BIN。

| 函式範圍 | 指令／bytes | 已確認契約 |
| --- | --- | --- |
| 8282..8294 | 5／18 | fresh BFB0 byte 與 unsigned >=4 predicate |
| 829E..82C8 | 16／42 | fresh ROM slot4004C、低32位 index×12、指標方向、a2=12、JR t1 |
| 10564..10586 | 12／34 | 初次 predicate 與條件後再次 byte load/store，不合併讀取 |
| 1063C..10642 | 2／6 | 原存在的 a0=0 後尾呼叫105C8 |
| 10642..10692 | 32／80 | 間接入口、fresh counter 低8位、unsigned threshold、raw return／原尾路徑 |
| 10692..106B8 | 12／38 | input0→1、低32乘1000、BFB4=1、原排程引數 |
| 106B8..106EC | 21／52 | 間接入口的 raw return、非零後 gate／排程、恢復原回傳 |
| 107B2..107C0 | 4／14 | 1041A opaque 地址與原引數轉交106B8 |

[完整規格](native-specs.json)、[raw／完整 canonical／新鮮局部反組譯](candidate-evidence.json)、[主 ELF 審核](staged-readonly-audit.json)均保留來源地址。[獨立控制契約](independent-control-contract/contract.md)與[獨立建置審核](independent-control-link/README.md)提供另一路核對。未讀 ROM slot 內容或新增 data payload 範圍。

10564 的第一次判斷和第二次讀取不能合併；後一次255仍按原碼繞回0。10642 的 entry a4 是間接呼叫引數，entry a1 是 raw unsigned threshold，entry a2 在達標路徑轉交105C8；回呼返回值未達標時原樣留下。106B8 保存同樣的 raw result，不讓排程回傳覆蓋它。這些均是靜態指令契約，未觀察實體執行。

106AC/106B0 的原地址為1049A，重用現有20B `tsl9_rf_cancel_1049a`，新增 strong hidden alias `tsl9_internal_rf_cancel_1049a`。alias 與原私有函式須同 section/value/size/type，沒有第二份程式。初次映射缺漏已在 plan 更正，初版保存於 [preimage](historical-producer/plan-before-rf-alias.md)。107B4 的1041A則維持角色未明的 opaque 地址；不讀內容、不宣稱可呼叫型別或實體 ABI。

Unit 兩語各3876B／6 public／6 UND／24 reloc。23物件 platform C／C++各86436／86556B，48 public＋17 hidden／118 UND／760 reloc／413B RO。新增8實體函式；原231實體／247名稱／16aliases與所有舊RO及向量契約保持。舊22個component有21個raw SHA不變，RFtimer容器因新alias改變而原12函式本體不變。

RET stub RED 兩語實際失敗（8本體全不符），GREEN兩語8本體／8JAL／8pairs通過。RF alias 缺漏 RED 兩語只在alias失敗、12舊本體皆通過，GREEN皆通過。主4次編譯472 body checks，另列RF alias RED/GREEN48舊本體檢查。這是交叉編譯／靜態證據，並非功能覆蓋百分比。

四個原外部下游829E／10564／106B8／107B2已定義；新增1041A opaque引用。118 UND＝42 layout/data＋65 direct callee＋9 callback地址＋2 opaque地址。下游105C8及其他未重建函式保持明確依賴，沒有dummy或猜測配置。

來源仍固定 server V4.1.00，不能代表原機V4.1.60。見[可燒錄條件](native-target-status.md)。全程離線、未執行或模擬 target、未操作硬體。
