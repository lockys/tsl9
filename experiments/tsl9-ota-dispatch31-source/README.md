# OTA dispatcher continuation at 0x14848

`0x14848..0x1487e`（結尾不含）54 bytes 以指令重建，沿用原 dispatcher 的暫存器和堆疊 frame，不能獨立呼叫。靜態指令顯示三次透過 `0x40048` 所載函式指標呼叫，分別設定長度 112、12、12，以及堆疊目的位址；之後將 `s2 - 2` 截為 16 位並右移一位。函式指標語意及硬體效果尚未證實。下一段自 `0x1487e` 開始。

以 Android NDK 27.1 LLVM 執行 `scripts/verify-full-source-isolation.py`：226 檔隔離來源建置通過；C、C++ 的新段均檢查 section、symbol、無 relocation 並逐 byte 比對原始載體。因新段無 PC-relative 指令及 relocation，不需原址連結才能確定其位元組。兩個 76,800-byte 候選 SHA-256 均為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。既有條件連結失敗負向控制通過；在隔離副本把 `li a2, 112` 改為 `li a2, 113`，建置因位元組比較失敗退出，未產生候選 BIN。

隔離來源仍含不透明原始載體；嚴格連結仍缺 resident ROM。這些結果不證明完整來源重建、執行行為、硬體安全或可燒錄性。
