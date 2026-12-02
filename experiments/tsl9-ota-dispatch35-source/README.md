# OTA dispatcher continuation at 0x148b4

`0x148b4..0x148de`（結尾不含）42 bytes 是既有 dispatcher frame 的延續，不可獨立呼叫。靜態指令將 a2 加一後，以 s0 為基址讀取半字；若 a0 無號小於讀值則跳至 `0x148de`。否則將讀值寫到 stack frame（`sp+48+2*a3`），更新 a3 與 a2 的低八位後跳回 `0x1488e`。資料與業務語意、執行效果尚未確認。下一段從 `0x148de` 開始。

Android NDK 27.1 LLVM 隔離建置複製 230 個來源檔；C 與 C++ 檢查 section、symbol 及兩個 relocation，於 `0x148b4` 原址連結並逐 byte 比對原始載體。兩個 76,800-byte 候選 SHA-256 均為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。既有條件連結失敗負向控制通過；另在隔離副本將 `andi a2, a2, 255` 改為 `andi a2, a2, 254`，建置因原始位元組不符而失敗且未產生候選 BIN，隨後還原副本。

**覆蓋限制：**條件完整 payload 連結檢查仍使用此片段的原始載體，並未驗證該條件連結包含新編譯片段；新片段的編譯、原址連結、位元組比較及候選替換由候選建置執行。隔離來源仍含不透明原始載體；嚴格連結仍缺 resident ROM。靜態結果不證明完整來源重建、實際執行、硬體安全或可燒錄性。
