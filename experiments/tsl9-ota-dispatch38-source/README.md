# OTA dispatcher continuation at 0x1491a

`0x1491a..0x14928`（不含結尾）14 bytes 是既有 dispatcher frame 的延續，不能獨立呼叫。靜態指令將 s2 減二，取其低 16 位與 8 做無號比較；大於 8 則跳至 `0x14098`，否則繼續 `0x14928`。這是指令層觀察，不證明資料語意或實際執行。參考原始指令記錄 `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` 及 `src/native/tx_candidate/full-image-payload.json`。

Android NDK 27.1 LLVM 隔離建置複製 233 個檔案；C 和 C++ 均檢查 section、symbol、relocation，原址連結後逐 byte 比對載體。兩個 76,800-byte 候選 SHA-256 均為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。條件連結失敗負向控制通過；隔離副本將 `c.li a5, 8` 改為 9 的負向控制亦因位元組不符而拒絕，未產生候選 BIN，隨後還原。

**限制：**條件完整 payload 連結仍使用原始載體，未驗證該連結含新編譯片段；候選建置另行原址連結、比較並替換片段。隔離來源仍含不透明原始載體，嚴格連結缺 resident ROM；這些靜態結果不證明完整來源重建、執行行為、硬體安全或可燒錄性，未操作硬體。
