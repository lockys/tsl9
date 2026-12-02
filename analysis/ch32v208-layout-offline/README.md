# 原機型號與 BOOT／RAM 配置：離線來源核對

## 結論和證據界線

既有 [照片紀錄](../../experiments/tsl9-ch32v208gbu6-evidence-20261029/README.md)稱使用者提供的**原板**近照可辨 `CH32V208`、`GBU6`；這是照片所示單板的印字紀錄，不是 firmware 字串推斷，也不是晶片讀回。照片不在本儲存庫，本次無法重新查看或驗證印字；不能因此確認其他板或內部配置。WCH [官方型號表](https://www.wch.cn/products/productsCenter/mcuInterface?categoryId=74)列有該料號／QFN28，仍不能由此推定實機選項。

## 固定的一手參考與實際位址

[WCH 官方 CH32V20x linker 範例，commit b375bbbc7dfe8642d6fb7c17e6d3207ee1c3c9c1](https://github.com/openwch/ch32v20x/blob/b375bbbc7dfe8642d6fb7c17e6d3207ee1c3c9c1/EVT/EXAM/SRC/Ld/Link.ld) 的原始 bytes 保存在 [wch-Link.ld](wch-Link.ld)，SHA-256 `18609aa8a4242c951421648b8db3b5eee79856b61c654bdad56d7fde400aa95d`。範例註解列出 D8W／CH32V208x 的 Flash/RAM 128/64、144/48、160/32 KiB 配置；該檔實際啟用的卻是 **CH32V203 D6 64/20 KiB**，不能直接作為原機 linker。這是 SDK 範例，不是裝置設定讀回；不由數值推定 alias 或 `0x40000` 的實體種類。

以範例給定 Flash `0x00000000`、RAM `0x20000000` 為連續映射，且原 APP 不重映射為條件：

| 參考配置 KiB | Flash 半開範圍 | RAM 半開範圍 | APP 和 RAM 靜態範圍 |
|---|---|---|---|
| 128/64 | `[0,0x20000)` | `[0x20000000,0x20010000)` | APP、清零區及 16-byte stack frame 數值上均容納 |
| 144/48 | `[0,0x24000)` | `[0x20000000,0x2000c000)` | APP 容納；清零末端超出 2,392 bytes，stack frame 亦超出 |
| 160/32 | `[0,0x28000)` | `[0x20000000,0x20008000)` | APP 容納；清零區及 stack frame 不容納 |

[原 APP reset 分析](../../experiments/tsl9-reset-state-bootstrap-contract/readme.en.md)記錄清零 `[0x20004080,0x2000c958)`；[clock frame 分析](../../experiments/tsl9-clock-reset-noninterference/readme.en.md)記錄 `[0x2000fff0,0x20010000)`。`0x20010000` 是 64 KiB RAM 的半開上界，不是可解參考的 byte。APP 以 `0x8000` 為假設基址，76,800 bytes 為 `[0x8000,0x1ac00)`；這些數值容納不證明 RAM 所有權、Flash 可寫、stack 深度或執行安全。

[BOOT 靜態核對](../../experiments/tsl9-bounded-boot-shape/readme.en.md)使用 ID2580 V1.0.00 解碼檔作候選，PC 以 **假設** `0x1000` 為基址；其 E 路徑的延遲跳轉目標為 `0x8000`。ID2966 V4.1.60 APP 初始 JAL 指向 `0x186aa`，reset 最後跳 `0x40000`。BOOT 頁面限制及 75 個 APP 頁數在數值上相容，但不證明該 BOOT 已安裝、接受內容、成功寫入或啟動。[原 BOOT 與固定 WCH SDK Flash helper 的細節比較](../boot2580-fast-routines-comparison/README.md)顯示有無 timeout、狀態檢查及 256-byte 對齊等風險；SDK 的粒度不能直接視為實機粒度。

[WCH 固定版本 resident 參考](../../experiments/tsl9-wch-official-v140/readme.en.md)提供官方 V1.31／V1.40 HEX 的來源與雜湊。APP 的 V1.3 前綴比較只支援候選比對，不能辨識已安裝 resident 或證明 ABI；`0x40000` 跳轉也不代表 APP 所在 Flash 需延伸到該位址。

## 可重現檢查

從 repo 根目錄執行：

```sh
python -B analysis/ch32v208-layout-offline/check.py
python -B experiments/tsl9-bounded-boot-shape/check.py
python -B analysis/boot2580-fast-routines-comparison/check.py
```

第一項固定本地官方 linker、完整候選 BOOT 雜湊、APP 長度及兩個允許的 APP 窗口，並核算三組範例區間；不讀排除的 APP 區間。第二項比對 BOOT 錨點與 APP 窗口；第三項驗證 BOOT 與固定 SDK 的指令／操作序列及負向測試。所有結果是靜態檔案和算術，無目標執行、硬體連線或刷機。檢查依賴既有本機檔案，缺檔應報錯，不能以其他版本代替。

## 對可刷原機有用的下一步

離線優先工作是把 [BOOT W 的地址／範圍稽核](../boot2580-w-range-2026-11-01/README.md)、[擦寫順序](../boot2580-fast-routines-comparison/README.md) 和 APP／resident／設定保存區彙整成**每個實際寫入與擦除區間的證據表**：追蹤 1 KiB OTA page 到 256-byte helper 的目的地址、整數邊界、可觸及的低地址與讀回條件，明確標示來源版本及未知佔用，並加固定輸入的邊界負測。不要把候選 BOOT 或 SDK 範例提升成已安裝事實。這能發現靜態地址衝突，但仍無法證明硬體可刷。

要跨越實機識別缺口，最小新證據是可重新檢視的原板近照來源，以及合法取得、可對應該板版本的原機 BOOT／resident／記憶體配置或完整備份；再分別核對更新恢復、IRQ、ROM ABI 和實際執行。現有候選不得標記為 flash-ready。
