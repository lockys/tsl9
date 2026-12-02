# OTA dispatcher continuation at 0x1488e

`0x1488e..0x1489a`（結尾不含）12 bytes 是既有 dispatcher frame 的延續，不可獨立呼叫。靜態指令以無號比較 `a2 < s2`，成立時跳至 `0x148b4`；否則設定 `a1=sp+48`、`a2=112`、`a0=0`，接續 `0x1489a`。這些值的業務語意尚未證實。

Android NDK 27.1 LLVM 隔離建置複製 228 個來源檔；C 與 C++ 均檢查 section、symbol 與分支 relocation，於 `0x1488e` 原址連結並逐 byte 對照原始載體。兩個 76,800-byte 候選 SHA-256 均為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。既有條件連結失敗負向控制通過；在隔離副本將 `li a2, 112` 改為 `li a2, 111`，建置因新片段原始位元組不符而退出，未產生候選 BIN，隨後還原副本。

隔離來源仍含不透明原始載體；嚴格連結仍缺 resident ROM。靜態結果不證明完整來源重建、實際執行、硬體安全或可燒錄性。下一段從 `0x1489a` 開始。
