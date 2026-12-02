# OTA 加總校驗碰撞：離線可重現檢驗

## 問題與結論

具體問題：當原 APK 的下載頁 CheckCode 與 BLE W 的 sum8 都符合時，是否能排除頁面資料變動？**不能。** 使用保存的 V4.1.00／ID2581 原廠解碼影像重建的第 0 頁，在不改頁號和長度下，一個資料 byte 加 1、另一個減 1，兩項加總均不變。這是對加總完整性界限的新負面實例，不是對未見之其他裝置檢查的證明，也不是映像認證繞過或硬體接受證據。

## 證據範圍

- 原廠下載留存與來源：`firmware-downloads/legacy-options-2026-10-20/README.md`、`catalog.json`。ID2581 解碼 BIN 76800 bytes，SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，並與 `apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin` 相等。來源版號為伺服器標籤，非硬體適用性證明。
- 保存 BOOT ID2580 的 W 數值接收和啟動分析見 `analysis/tsl9-ota-image-contract-2026-10-21/boot-contract/README.md`；APK 原碼鏈、CheckCode 與 sum8 見同層 `apk-contract/README.md`、`sources.json`。先前留存的 75 頁原回覆核對見 `analysis/candidate-ota-2026-10-20/transport-audit-final.json`；本工作區未假設原回覆 JSON 仍存在。
- 本實驗依既有分析把影像切為 75 個 1024B 資料頁，前置 BE16 索引，**這些是合成頁而非原伺服器回覆**；未輸出 OTA 封包。1026 長度是本實驗選定形狀及保存 BOOT GATT W 的條件，並非聲稱 APK 下載驗證硬編碼此長度。APK 的 index 與 CheckCode 檢查、W 的 sum8 是分層條件，本工具不是 APK 或 BOOT 模擬器。

## 重播與測試

在 repository 任意工作目錄執行 `python -B analysis/ota-checksum-collision-offline/verify.py`（或使用腳本絕對路徑）。程式只讀兩份本地影像，在記憶體做運算，無網路、無硬體、無執行韌體及無產物輸出。

- 正例：核對兩份影像與已知 SHA256，75 個合成頁的長度、BE16 索引及 sum16。
- 負例：只增加一個資料 byte，原 CheckCode 與 sum8 均不再匹配。
- 碰撞：再將另一資料 byte 減一，資料已改但原 CheckCode 和 sum8 同時相等；實際第 0 頁偏移 2 和 4，CheckCode 17232，sum8 173。
- 邊界對照：即使重新計算 CheckCode，頁號錯誤和截短仍被本實驗模型的獨立頁號／長度條件拒絕。這不是 APK 全部拒絕路徑的測試。

CheckCode 使用原頁資料計算，因此正例主要驗證合成頁構造而非獨立驗證真實伺服器的 CheckCode；真實值須依前述留存報告，或取得原回覆重核。碰撞只說明兩個加總無法偵測這種差異，不能推論 R 讀回、Flash 驗證、其他驗證或實機更新必定接受。未驗證目標硬體、BOOT 配對、ROM ABI、復原或啟動；不可據此刷寫。
