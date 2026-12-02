# R73：初始化 callback 與直接 helper 閉包的 C/C++ 重建

本輪已離線重建 30 個 RV32 程式區塊（2,064 位元組、708 條原始指令），包含 13B5C、16C6C、170E2 三個初始化 callback，以及由實際直接呼叫追出的 27 個必要 helper。成果會同步至指定專案；本頁的機器收據可區分 workspace-stage 與 actual-destination。

## 實作與證據

- 新模組：[target_startup_callbacks.c](../../experiments/tsl9-contract-model/src/target_startup_callbacks.c)、[標頭](../../experiments/tsl9-contract-model/src/target_startup_callbacks.h)。C/C++ 皆可編譯；以 naked 函式與明確 RV32 指令保留暫存器 ABI，void(void) 是組譯發射入口，不代表還原出原始 C 函式型別。
- 原始碼範圍：[callback-direct-closure-code.json](callback-direct-closure-code.json)。最多 32 個區塊／8,192 位元組的直接依賴追查實際在 30 個／2,064 位元組收斂；無待處理 entry 或解析停止條件。沒有因此補讀間接目標或資料內容。
- 69 個直接轉移為 68 個 4B JAL 與 1 個 2B C.JAL，另有 20 組 PC-relative 位址（19 I-form、1 S-form），共新增 109 筆重定位。C.JAL 使用 0x2001 編碼及 R_RISCV_RVC_JUMP，避免編譯器擴成 4B；原指令非重定位位元及完整函式長度均逐一核對。
- 七個既有私有函式以 hidden strong alias 共用同一個 section/value/size，沒有複製本體。8294 的別名位於實際編譯的 target_dispatch_layout.c；retired target_dispatch.c 維持原樣。
- 13B66 的半字讀取仍指向 config_records+2；原始 8-bit counter 回繞、fresh reads、完整 32-bit 狀態比較、tail return 及失敗路徑保留。16C6C 的計數器由 255 回到 0；數值判斷不改成飽和或統一布林值。
- getter／setter 與 helper 保留原 GP 與 PC-relative SRAM 數值位址。既有零大小 RAM anchor 加 signed addend 只表達位址關係，不推定 C 結構邊界、欄位名稱或物件大小；沒有增加 RAM storage 或初始化資料。

## 實際驗證

[原生稽核](native-destination-audit.json) 與 [目的地驗證](destination-verification.json) 是實際交付後的證據。驗證涵蓋新 unit、整體 platform、code-only layout、RAM layer、host fixture，以及受 alias 影響的既有 unit；retired dispatch unit 另作原有行為回歸，不能用它證明新 layout alias。

| 項目 | R72 | R73 |
|---|---:|---:|
| 原生 physical bodies | 286 | 316 |
| FUNC 名稱（含共體別名） | 330 | 367 |
| 編譯 component | 34 | 35 |
| public / hidden | 72 / 44 | 102 / 51 |
| 重定位 | 1,840 | 1,949 |
| platform UND | 218 | 202 |
| RAM layer UND | 180 | 164 |

兩語主驗證 cohort 為 692 次本體核對（每語 unit30＋platform316）；另驗證全部既有 286 本體的原始字節不變、28 個未改 component 的 SHA 不變、原 RO 1,441B 與既有 opaque initializer 136B 不變。六個被追加 alias 的實際 TU 保留完整 R72 檔案前綴。

凍結的 host fixture 仍為 130 rows，每語 2,540 checks／0 failures；97 個 native guards 與總計 106 個 host input hashes。R57 原 53 個 C/H 以 43 個整檔＋10 個精確前綴保存，九項完整前次容器前綴檢查通過。Host fixture 不是原機或 RV32 執行。

## 仍未知／不可燒錄

17 個既有 UND 有了真實本體；新增 A27A→9E8E 的 address-only UND，淨減少 16 個。9E8E 不在本輪 direct-only 准入範圍，維持未解析，沒有讀取其本體。九個 JALR 仍須既有 provider／原執行環境，不能把直接依賴收斂當完整 runtime 閉包。

剩餘 164 個 memory UND 仍全部使最終連結失敗，未忽略未解析符號，也未產生 final executable 或 BIN。38 個 SRAM／initializer 符號保持不變，RAM backing 仍為 35,152B NOBITS。

固定分析輸入是 server V4.1.00，並非截圖中的裝置 V4.1.60 dump。實體 MCU／PCB／晶振、resident ROM ABI 與可呼叫性、RAM0/4/8、完整 BOOT/root、實體 IRQ/stack、最終 VMA/LMA 與原 BLE OTA 接受條件都尚未證實。未執行原始或重建韌體、模擬器或硬體操作；未使用真實 UID/VIN/key，未連線第三方 API、BLE、CAN、SPI 或 Flash。

## 本機驗證入口

在專案目錄執行：

```powershell
.\verify.ps1 -Suite target-startup-callbacks-native
.\verify.ps1 -Suite target-startup-callbacks-native -Cpp
.\verify.ps1 -Suite image-memory-relocatable
```

最後一項只產生可重定位驗證物件，並確認 strict final link 因 164 個真實 UND 失敗；它不是可燒錄輸出。
