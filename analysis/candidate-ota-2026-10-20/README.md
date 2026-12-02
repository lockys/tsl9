# 候選 BIN → 藍牙 OTA：離線資料鏈核對

本輪延續完整目標：由 C/C++ 重建並證明可經原藍牙 OTA 寫入原硬體。**目標尚未完成**。本輪新增的是候選產物與保存 API／APK／BOOT 接收契約之間的靜態證據；沒有連網、執行 APK／韌體、模擬硬體、連接模組或燒錄。

候選 BIN 位於 [既有候選目錄](../../candidate-bin/ch32v208-2026-10-20/README.md)，仍為 76,800 bytes，SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`。C／C++ 兩路實際產物及建置收據均重新對應；未修改 BIN、原始核心、舊封存或驗證條件。這是原指令與原載體的忠實重建，沒有新增高層功能。

## 新增的直接證據

`transport-audit-final.json` 與可重算的 `audit_transport.py` 記錄以下資料鏈：

1. 從目前交付候選 BIN 重新建立 75 頁，每頁為大端頁碼 2 bytes + 韌體 1,024 bytes。
2. 與四份已保存 API 回覆中的全部 `hex[]` **逐位元組一致**；頁碼連續、全部 `CheckCode[]` 加總校驗通過。
3. 75 × 1,026 = 76,950 bytes 的整體傳輸頁面，與已保存的官方 transport 檔完全一致。來源是過去已取得的回覆，沒有再次呼叫 API。
4. 按原 APK 的 `tx()` 規則計算 W frame：`55 7F | 57 | 04 02 | page | sum8`，每頁 1,032 bytes，75 頁共 77,400 bytes。這是主機端整數與 bytes 計算，沒有傳送。
5. 分片 payload 上限 20 bytes 時，每頁 52 片、末片 12 bytes；上限 244 時，每頁 5 片、末片 56 bytes。20／244 是資料片上限，對應常見 ATT MTU 23／247；不是已協商到的實機 MTU。全數重組與 frame 相符。

每頁 offset、hash、校驗值、frame hash、分片數與來源檔 hash 均在 JSON，不包含裝置 UID／VIN，也沒有建立真實裝置的 U／S／E 控制 frame 或 OTA 傳送程式。

## 接收模式與範圍

獨立核對見 `receiver-review/README.md`、`receiver-review/review.json`，證據來自原始 BOOT／Runtime 與既有保留原指令的模型。

- BOOT 的 Runtime 更新 W 分支接收 1,026-byte payload、頁碼 0..95，目的基址數值為 `0x08008000`。候選頁碼 0..74 在範圍內；最後一頁從 `0x0801A800` 到 `0x0801AC00`，對應低位址模型 `[0x8000,0x1AC00)`。
- Runtime 自身的 W 分支目的基址是 `0x08001000`，頁碼 0..27；它是另一個方向的 BOOT 更新分支，不能拿來直接寫入這份 75 頁 Runtime。
- 原 App 的 Runtime 更新模式必須先要求 Runtime 轉入 BOOT，再在 BOOT 啟動 Runtime 更新。切換／啟動仍受裝置回覆中的 14-byte 上下文、既有狀態及 ROM／回呼行為約束。截圖中的 12-byte UID 不能替代完整上下文。
- 收到 W／E 或符合數值範圍，不等於實際 Flash 寫入、完整映像校驗、斷電恢復或重新啟動已成功。ROM copy／Flash helper、指標對齊及真實存儲仍須相應證據。

上述位址是原指令觀察到的數值契約，不是本輪量測出的實體 Flash map。

## APK `PageSize`／`PackSize` 的實際含義

獨立全提取檔引用核對見 `apk-review/README.md` 與其證據 JSON。原程式先設 `e.PageSize = g/n.length`，卻比較 `r.PageSize != e.PackSize`；在所查來源中未找到 singleton 的 `PackSize` 定義／賦值。

本輪直接讀取四份保存回覆，確認它們都有 `PackSize=1026`，**沒有 `PageSize`**。在普通、未額外修改 prototype／物件的 JavaScript 環境中，該處為 `undefined != undefined`，結果 false，因此不能聲稱保存的回覆一定卡在這裡。若回覆改成有數值 `PageSize`，而 `e.PackSize` 仍 undefined，結果會不同。這只是局部條件推導；沒有證明完整原 App 在實際微信／Android 環境完成更新。

## 尚未證明的必要條件

完整要求逐項見 [completion-ledger.md](completion-ledger.md)。CH32V208／D8W 仍是候選；主晶片料號、PCB／晶振、resident ROM／BLE ABI、ROOT、低 RAM／stack／IRQ 所有權、缺失的 272-byte lookup tail、原機 Flash／BOOT 配合、更新恢復及重新開機後功能仍欠實證。留存 Runtime 僅關聯 V4.1.00，不能等同截圖 V4.1.60。

`target_ready=false`、`ota_verified=false`、`goal_complete=false`。本輪沒有將 BIN 包裝成已驗證的升級包，也沒有放寬接收條件、改認證或補造缺失 bytes。

下一個能改變平台判斷的最小輸入是主晶片完整料號、PCB 版號與晶振標示。已合法取得且可對應版本的 BOOT／ROOT／ROM／Flash 檔案，也可繼續離線核對；目前沒有這些新來源。
