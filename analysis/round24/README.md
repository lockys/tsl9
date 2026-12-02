# R24：A212 下游 C/C++ 與 RV32 功能物件

2026-10-18。已將免打擾的 A212／A128 模式 producer 接回既有核心，新增的同一份 C 來源能以 C11／C++17 在主機測試，也能獨立編譯為 RV32 物件。**最終原機藍牙 OTA BIN 目標仍在進行；本輪沒有 linked firmware、可刷寫 BIN 或硬體驗證。**

程式：[dnd_actions.c](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/dnd_actions.c)、[介面](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/dnd_actions.h)、[共用 RAM adapter](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/general_helpers.c)、[行為測試](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/tests/test_dnd_actions.c)。

## 實際新增

| 範圍 | 已實作 | 尚有限制 |
| --- | --- | --- |
| A212／A128 | 模式／selector、優先分支、倒數、cfg 分派、BF0C 待處理值、四個 BF34 byte store | BF0C／BF34 是請求狀態，不能當成 CAN 送達或實體動作 |
| B574／B57E、81DE、10692 | byte 儲存、完整 raw-word 判斷、間隔 helper、狀態與清除排程 | CEBA 僅此呼叫所需的固定四次 store，沒有宣稱 generic 三參數入口 |
| 9E8E／9E94／9EE2、A20E | 回呼清除、priority 位元與延遲刷新、固定參數入口 | 排程需 backend；不假定同步執行或真實時間 |
| 接入既有模型 | 170E2 直接執行 A212；BLE／kernel、registry 回呼沿共用 RAM 路徑使用新實作 | ROM／硬體 primitive 缺少或未知仍停止，不使用原始 BIN 執行來補洞 |

保留完整 raw0x100 與 raw0 的差異、低 32-bit 乘法、先存 countdown 再讀 cfg 的順序；selector 跨 A128 保留，cfg／task 在指定位置重新讀取。ROM56 僅需已知 bit0，9E94 對 gp354 只需 bit0，而9EE2的零值 gate 需要完整 byte。

新模組不包含 tf_model、RAM 大陣列、heap、MMIO、radio 或原機 startup。RAM／ROM／排程與已移植的16F4A透過 callback 明示供應。沒有未解析 ELF 符號不表示這些外部執行條件已完成。

## 驗證證據

| 本輪主代理的 suite | 每種語言的結果 |
| --- | --- |
| 新 actions | 13 組／10,946 項／0 失敗 |
| 既有 core 更新後 | 19／612／0 |
| 12 項受影響 regression suite | 100／11,079／0 |
| 主機合計 | 132／22,637／0；C 與 C++ 各執行一次 |

原 R23 上的新 actions 測試先編譯成功但出現 7,413 項失敗；後續獨立審查指出 nested16F4A 的實際停止位置被 B594 覆蓋，新增測試重現兩項失敗後修正。[初始 RED](actions-red.json)、[橋接 RED](actions-integration-red.json)、[最終主代理收據](test-results.json) 均保留。初版測試誤用 NC-only dispatch 呼叫9E8E，已改由真正 registry／runtime 入口驗證，沒有為此擴大錯誤的 API。

獨立複核重新從固定 bytes 核對 17 區間／497 條指令，另重跑 C／C++ 與獨立探針，見 [合約](independent-contracts/README.md) 與 [最終審查](independent-contracts/final-review.md)。這是語義與重建 host 行為證據，沒有執行／模擬原始韌體。

[RV32 建置收據](native-build-results.json)：NDK Clang18.0.2，rv32imac／ilp32，freestanding；C／C++ 物件為 ELF32 little-endian RISC-V ET_REL、entry0，3,832／4,016 bytes，沒有未解析符號或可寫 allocated section，保留 C ABI exports。**ET_REL 不是原機執行映像，也未證明原機核心／ROM ABI 相容。**

目的目錄交付後的實測收據：[verification-local.json](C:/Users/locky/Documents/projects/re-tsl9/verification-local.json)。完整本輪 regression 是 staging 跑的；目的目錄重跑範圍另列，不合併冒充。

## 原機目標仍缺什麼

來源固定為 server V4.1.00 Runtime 76,800 bytes、base0x8000、SHA-256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，不是使用者 V4.1.60 裝置的完整 dump。不能直接把此版本的位址套用到另一版。

[原機條件](native-target-status.md) 區分已知入口／頁格式與未確認的板身份、ROM／SDK、startup／linker／IRQ、BLE／Flash／CAN 執行層、rootloader／接受及恢復條件。尚未收到硬體型號與完整 Runtime／混合映像選擇的回覆，不自行假定。

下一項必要軟體工作是將原核心五個入口也移到 freestanding 執行層，並繼續補齊必要 consumer／runtime 與離線 image 結構驗證。這些仍不能代替原機相容性證明。

## 交付邊界

基線：[source-baseline.json](source-baseline.json)。R19、R23 的 manifest／驗證收據保留於專案 evidence；R20–23 封存不改寫。更新前受影響檔案另保存於本輪 prior-product，目的檔案逐一比對 hash。全程離線，不存取第三方 API、不連接 BLE／CAN／UART／Flash、不刷寫。
