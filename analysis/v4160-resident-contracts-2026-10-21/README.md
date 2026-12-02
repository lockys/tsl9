# V4.1.60 resident 呼叫與可讀 C/C++ 契約

這輪以已交付的 614-allocation / 7,238-RELA 原始指令整合為基線，研究依賴如何被消費，新增 `experiments/tsl9-v4160-contract-model` 的可讀 Flash 呼叫模型。原 `tsl9-v4160-startup` 程式、31 個 UND、原數值見證與舊版 host 模型保持原樣。沒有可燒錄的重建 BIN。

## 已確認的原始指令事實

- `197BE` 只從 entry a0 取目的地址、a2 取來源；依序呼叫解鎖、頁面處理、固定 256-byte word-copy、上鎖、`19764`，普通返回 0。沒有舊模型的 CSR 中斷遮罩或 status=49 寫入，沒有檢查前述 helper 的硬體成功結果。
- `19764` 存取 `E000F000`、讀 GP+382 的 u8，設定 compare、輪詢狀態，最後停用控制 bit0。原始指令與已存 SysTick 宣告相符；計時單位與實體成功仍未知。
- `199E2` 路徑建立 64-byte record，+8 存 `08077C00`、+56 存 `1979A`、+60 存 `197BE`，交給 nominal slot `400A4`。該呼叫非零返回會進入原本自迴圈。沒有已知直接 caller 證明 `197BE` 是 OTA 路由。
- `909A` 路徑把 `901A` 交給 nominal slot `40080`；本地 registry 依 12-byte slots 保存 callback / payload，條件回呼返回值會被後續指令覆寫。原 resident 如何呼叫這個入口仍未知。
- 17 個 literal 位址共有 16 個呼叫點：15 個使用 nominal slot `4003C`，另 1 個使用 `401B0` 並帶兩個指標。已列出實際 a0..a7 的資料流與返回 a0 的使用位置，沒有假定未知呼叫會保留所有暫存器。

## 候選 SDK 支持的推論

已保存的 WCH V1.40 宣告把 `4003C` 對應成 TRUE=相同的 BOOL 比較 API，`4004C` 才是 copy API。這能改善候選語義分類，不能證明原機 slot word 或被呼叫函式的內容。保存的 candidate snapshot 中 `4003C` word 指向 `20000442`，該低 RAM 本體不在已留存區域目錄，不能補成已知實作。

RV32 編譯器以 11 個 static assertions 核實同一標頭的 `bleConfig_t` 為 64 bytes，+8 為 `SNVAddr`，+18 為 `TxNumEvent`，+44/+48 為候選溫度/校正回呼，+56/+60 為 Flash read/write callbacks。原 record 與這些偏移吻合；`SNVAddr` 的原 SDK 註解指向 bonding information 保存。這支持 BLE 配對/非揮發儲存 hooks 的推論，不是原 V1.3 resident ABI 或 OTA 的證明。+18=3 不應被叫作 Flash/OTA mode。

即使先假設 `1A638` 比較 API 讀 6 bytes，首次未遮罩 u8 的候選讀域末端仍可能到 `1AC38`，比留存映像末端多 56 bytes；後續迭代還需要未知呼叫返回並保留預期暫存器。這是候選契約無法閉合的反例，不是實體越界存取斷言。所有 31 UND 繼續保留。

## 可讀模型與驗證

新 C11/C++17 模型只透過顯式合成 provider 描述 MMIO、RAM byte、來源載入與目的寫入。原六個範圍 294 bytes 逐段驗 hash。每一步的 HALT/TRANSFER、未知狀態/GP/scale、輪詢預算、未對齊來源及部分已知值都有 host 測試；普通返回 0 不會被當成硬體寫入成功。獨立 `model-review` 核對原始 PC、模型與 actual host executables；目的地交付後重新編譯兩種語言。

`literal-abi/`、`registry-abi/`、`flash-callers/`、`sdk-layout/` 各自固定證據並提供只讀重算；`model-review/` 與 `delivery-review/` 分別審模型和新增檔案的交付邊界。這些分析收據可能引用原分析工作區的絕對路徑，屬來源綁定的研究紀錄；目的地 model 的 `verify.ps1` 使用專案內原始 BIN，可獨立重新編譯 host 測試。

所有操作離線，未執行/模擬原韌體、未操作 BLE/UART/CAN/Flash、未呼叫廠商端點或自動發布。本輪是原機執行契約的進展；原硬體、啟動/ROM/記憶體/中斷與 OTA 接受條件仍未通過完整證明。
