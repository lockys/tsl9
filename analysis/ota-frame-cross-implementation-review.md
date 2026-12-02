# 離線 W frame 交叉實作審查

`tests/test_ota_frame_cross_implementation.py` 執行實際 Java `FirmwareImage.parse(RAW)` 與 `Protocol.encode`，不是執行 APK 或 BOOT。Java 在 1024 bytes 資料前加兩位元組 big-endian 頁碼，`Protocol` 加 `55 7f`、`57`、big-endian 長度 `0402` 及從 command 到 payload 的低 8 位加總。每 frame 1032 bytes。Python 固定剖面的獨立逐欄、逐頁和完整內容檢查與其交叉比對；官方映像另比較 `ota_artifacts_offline.generate` 的所有 bytes，並由其 `reassemble` 驗證。先前測試用 `test_ota_full_image_contract.py` 的 Python frame 函數作參考，與被測實作同源的格式假設可能共同出錯；Java 比對降低此問題，但兩者仍可能繼承同一份逆向證據，並非獨立硬體或封包擷取確認。

對新鮮 C candidate 的 Java 輸出檢查 75 頁、頁碼 0–74、固定長度、checksum 和逐 byte 重組；保持 checksum 不變的兩 byte 變更、換頁、截斷、額外頁與頁碼 96 均須拒絕。嚴格頁順序同時拒絕 75 以上，無需假設 96 以下全部都是本測試允許的頁。固定 checksum 無法證明內容或順序。Python 生成器刻意只接受固定官方映像，candidate 不應繞過該限制；獨立 oracle 僅用於測試 candidate framing。既有 byte-identical gate 亦必須拒絕 candidate，不把此測試變成新的放行路徑。

重現：先依 `analysis/fresh-candidate-isolated-verification.md` 在全新專案外目錄建置，設定環境變數 `TSL9_FRESH_CANDIDATE` 指向其中的 `NOT-FLASH-VALIDATED-v4160-source-c.bin`，執行 `python -m unittest discover -s tests -p test_ota_frame_cross_implementation.py -v`；未設定時測試明確 skip，並非通過 candidate 驗證。需要 JDK 與本機固定輸入檔。測試本身核對 candidate SHA，但無法從 SHA 證明建置新鮮度；新鮮度依賴呼叫者提供的新建置目錄及建置紀錄。

本次本機新建 C/C++ 均為 76800 bytes、SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`，使用 C 輸出測試通過。沒有發現需修改生成器的客觀 framing bug。固定雜湊及 reference 不能認證來源；未連接設備、沒有目標執行或裝置封包驗證，不宣稱可開機、可 OTA 或安全燒錄。
