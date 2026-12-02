# R25：免打擾核心與模式的共用原生 C 來源

2026-10-18。已把原五個核心入口移入 dnd_actions.c，與模式 producer、查詢和15槽取消使用同一份 freestanding C。主機橋接改呼叫該模組並刪除舊的核心演算法副本。**最終原機 BLE OTA BIN 仍未完成；本輪交付功能來源與 ET_REL 物件證據。**

程式：[dnd_actions.c](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/dnd_actions.c)、[介面](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/dnd_actions.h)、[host adapter](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/general_helpers.c)、[獨立 module 測試](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/tests/test_dnd_freestanding.c)。

## 實作範圍

- 16F4A、17024、17048、170E2、17176，以及相關8個查詢／回饋／清除入口與908E取消。加上既有10個模式入口，模組共辨識24個入口。
- da_run_pair 明確保留兩個 raw32 參數；da_run 以 a1=0 保留舊介面。B57E→16F4A、170E2→A212、1049A→908E 都在同一模組內執行。
- 908E 仍按實際次序執行：可選 free→重新讀 task→清 callback word→清 opaque word→取消事件，僅處理第一個匹配。callback0也保留原相等比對語義。
- 保留 cfg live-pointer reload、170E2 的 captured pointer、raw0x100／FFFFFFFF 與 byte儲存差異、事件優先序、ROM128低8-bit已知結果及未知但未使用的ROM56返回。
- 單參數 registry 路徑沒有因擴大模組辨識而自動誤用二參數核心入口；kernel／BLE維持原本typed路徑。

這份來源只有stdint，不包含tf_model、主機RAM大陣列、heap、MMIO、radio或startup。仍有兩個明示本地 callee：9432回饋建構、13B5C報告。host會執行既有模型，原機仍需對應原生實作。ROM、RAM與排程也必須由backend供應。

## 實測

| 主代理 staging suite | C11 | C++17 |
| --- | --- | --- |
| 新獨立 module |9組／472項／0失敗|9／472／0|
| 既有 core |19／612／0|19／612／0|
| actions與新boundary回歸 |14／10,958／0|14／10,958／0|
| 12項相關 regression |100／11,079／0|100／11,079／0|
| 合計 |142／23,121／0|142／23,121／0|

新 standalone verifier只編譯模組與測試，不連結整個host模型。[初始RED](freestanding-red.json)在R24缺少核心API時成功編譯並失敗448項；[目前收據](test-results.json)記錄通過結果。獨立複核另以封閉callee allowlist與原bytes衍生案例驗證，見 [合約](independent-core/contracts.md) 及 [最終審查](independent-core/final-review.md)。

本輪重現並修正了13B5C內部TRANSFER位置被外層1716C覆蓋的問題：[主代理RED](report-boundary-red.json)及獨立pre-fix收據均保留，修正後保留81BA／13BD6與先前timestamp等副作用。

[RV32收據](native-build-results.json)：同一模組以rv32imac／ilp32編譯為C／C++物件7,040／7,476 bytes；四個C ABI exports，沒有未解析符號或可寫allocated section。唯一R_RISCV_CALL_PLT重定位指向模組內已定義的da_run_pair。**仍為ET_REL／entry0，需要目標連結與backend，不是可啟動BIN。**

所有測試都執行重建host程式與合成provider；沒有執行／模擬原始BIN、存取第三方API或接觸硬體。主機測試與原bytes靜態證據不等於原韌體執行結果或硬體驗證。

## 原機目標與交付

[原機狀態](native-target-status.md)列出未完成的BSP／ROM／IRQ／啟動／更新接受條件。固定來源是先前server V4.1.00 Runtime、76,800 bytes、base0x8000、SHA-256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，不是使用者V4.1.60硬體的dump；本輪沒有替使用者選擇混合或完整Runtime映像。

來源基線見 [source-baseline.json](source-baseline.json)。R20–24分析封存與歷史manifest不變。目的目錄的實際重跑及檔案身份見 [verification-local.json](C:/Users/locky/Documents/projects/re-tsl9/verification-local.json)；staging全套結果與目的目錄指定重跑分開記錄。更新前受影響來源保留於本輪prior-product。

下一項必要工作是原生化9432與13B5C及其必要依賴，並補齊板級runtime、consumer與映像結構／接受證據。目標維持為可由原機BLE OTA安裝的完整BIN，本輪沒有宣稱達成。
