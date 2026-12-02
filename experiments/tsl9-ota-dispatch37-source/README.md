# OTA dispatcher continuation at 0x148fc

`0x148fc..0x1491a`（結尾不含）30 bytes 是既有 dispatcher frame 的延續，不可獨立呼叫。靜態指令將 a1 與 a7 做 AND；結果為零時跳至 `0x148d8`，否則以 a5 索引將 a1 低半字存至 `sp+36+2*a5`，將 a5 遞增並截為低八位，再跳至 `0x148d8`。這只是指令層觀察，不證明資料語意或實際執行。下一段從 `0x1491a` 開始。原始指令記錄見 `analysis/v4160-gatt-ingress-2026-10-21/native/raw-closure.json`。

以 Android NDK 27.1 LLVM 執行隔離來源建置，複製 232 檔；C 和 C++ 分別驗證 section、symbol、relocation、原址連結和原始載體逐 byte 比對。兩個 76,800-byte 候選的 SHA-256 均為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。條件連結失敗負向控制通過；隔離副本中把 `andi a5, t1, 255` 改成 254 後，原始位元組比對拒絕建置，沒有產生候選 BIN，隨後還原。

**覆蓋限制：**條件完整 payload 連結仍使用這段原始載體，未驗證該連結包含新編譯片段；候選建置另外將原址連結、比較後的片段替換進候選。隔離來源仍含不透明原始載體，嚴格連結仍缺 resident ROM。以上靜態結果不證明完整來源重建、運行行為、硬體安全或可燒錄性；未操作硬體。
