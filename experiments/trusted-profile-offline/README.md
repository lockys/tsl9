# 離線設備／映像證據分類原型

這是獨立的純 JVM 實驗，**不是 OTA 授權或防護**；未接入、更未修改現有傳輸流程。現有 updater 仍可能傳送未經驗證的映像，請勿據此刷寫。此原型一律 `permitted=false`：沒有任何已證實的設備／映像可信配對，也沒有可配置的使用者白名單或正例授權。

映像分類以長度及 SHA-256 固定比對 `firmware-downloads/legacy-options-2026-10-20/catalog.json` 的三個解碼樣本：ID2580、ID2873、ID2966，分別 12、76、75 頁；這只是 22 個封存的子集，其他即使也是封存內容亦顯示 unknown。標籤僅為伺服器標籤。比對原始解碼檔 bytes，不辨識 PAGED 或補齊後的傳輸 bytes。雜湊比對只表明與本地記錄一致，不證明原廠簽章或適用性；檔名不參與辨識。

設備輸入使用 updater 的 `DeviceInfoSnapshot`：缺失與解析過的 A0 分開顯示，後者仍是未驗證的觀察，無論 byte 或模式均不構成設備型號或可信身份。短 A0 由現有 parser 拒絕。測試中的 A0 為合成資料，並非實機擷取。

無法證實每個檔案的硬體適用性、內嵌版本、BOOT／APP 配對、實際 Flash 幾何、裝置真實身份、簽章、復原及啟動；ID2580 與 ID2966 的配對尤其不可推定。離線分類不保證傳輸時 bytes／設備不變，也無法攔截任何入口。未連接設備、未刷寫。

## 離線硬體日誌分類

`python experiments/trusted-profile-offline/classify_capture.py <硬體日誌.jsonl>` 讀取 updater `HardwareCapture.snapshot()` 的 v1 JSONL，檢查標頭、筆數及 A0 欄位，列出未經驗證的 A0 觀察及已遮蔽 A8 記錄數；短 A0 不算觀察。格式檢查不是來源認證：日誌可偽造，A8 內容已遮蔽，不能得知認證成功、對端身份或設備／映像配對；輸出永遠不授權。這不是完整的所有記錄種類 schema 驗證器，也不會搜尋或輸出原始身份資料。測試：`python -m unittest discover -s experiments/trusted-profile-offline -p test_classify_capture.py`。

本次檢查 `artifacts/offline-images/ID2966-V4.1.60-tx-integrated/field-observations.json` 與 `docs/ota-e-response.en.md`：前者是使用者回報，明載無候選映像獨立原始捕獲；後者記錄 A0 byte 2 只能支持版本前綴，非完整版本或實體身分。`HardwareCapture.java` 將 A0 身分及 A8 payload 遮蔽。既有資料未建立可驗證的 fingerprint／A0／映像配對；截圖 hash 與封存 hash 均不能替代認證。這些結論不排除私有或尚未檢視的證據。

在 repository 根目錄用 JDK 執行（PowerShell 或 shell，輸出放系統暫存目錄）：

```sh
mkdir -p /tmp/tsl9-profile-classes
javac -d /tmp/tsl9-profile-classes tsl9-morphe/tsl9-updater/app/src/main/java/dev/tsl9/morphe/DeviceInfoSnapshot.java experiments/trusted-profile-offline/OfflineProfile.java experiments/trusted-profile-offline/OfflineProfileTests.java
java -cp /tmp/tsl9-profile-classes dev.tsl9.morphe.OfflineProfileTests firmware-downloads/legacy-options-2026-10-20/BINs
```

測試讀取實際封存檔，另檢查單 byte 偽造、整頁截短／延長、未知內容、缺失設備及短 A0。所有案例均拒絕，不代表其他測試或硬體驗證已完成。
