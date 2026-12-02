# OTA dispatcher continuation at 0x148de

`0x148de..0x148fc`（結尾不含）30 bytes 為既有 dispatcher frame 的延續，不能獨立呼叫。靜態指令先對 a1 與 a6 做 AND；結果為零時跳至 `0x148fc`。否則以 a4 索引將 a1 的低半字寫至 `sp+24+2*a4`，a4 遞增並截為低八位，跳回 `0x148d8`。這是指令層觀察，資料及業務語意、實際執行效果尚未確認。下一段從 `0x148fc` 開始。原始指令與控制流可參考 `analysis/v4160-gatt-ingress-2026-10-21/native/raw-closure.json`。

Android NDK 27.1 LLVM 的隔離驗證複製 231 個來源檔；C 與 C++ 均檢查 section、symbol 與兩個 relocation，於 `0x148de` 原址連結並逐 byte 比對原始載體。兩個 76,800-byte 候選 SHA-256 均為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。條件連結失敗負向控制通過；另在隔離副本將 `andi a4, t1, 255` 改為 `andi a4, t1, 254`，建置因原始位元組不符而失敗，未產生候選 BIN，隨後還原副本。

**覆蓋限制：**條件完整 payload 連結仍使用此片段的原始載體，並未驗證該條件連結包含新編譯片段；新片段的編譯、原址連結、位元組比較及候選替換由候選建置執行。隔離來源仍含不透明原始載體；嚴格連結仍缺 resident ROM。靜態結果不證明完整來源重建、實際執行、硬體安全或可燒錄性；未進行硬體操作。
