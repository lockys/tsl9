# OTA dispatcher continuation at 0x1487e

`0x1487e..0x1488e`（結尾不含）16 bytes 以指令重建，沿用 dispatcher 的暫存器與堆疊 frame，不可獨立呼叫。靜態指令將 `a2`、`a5`、`a4`、`a3` 清零，並設定 `a0=2047`、`a6=4096`、`a7=8192`；這些值的業務語意尚未證實。下一段從 `0x1488e` 開始。

以 Android NDK 27.1 LLVM 執行 `scripts/verify-full-source-isolation.py`：227 檔隔離來源建置通過；C、C++ 均檢查 section、symbol、無 relocation 並逐 byte 比對原始載體。此段無 PC-relative 指令或 relocation，因此無須原址連結即可確定其位元組。兩個 76,800-byte 候選 SHA-256 均為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。既有條件連結失敗負向控制通過；在隔離副本將 `li a0, 2047` 改成 `li a0, 2046`，建置以新段原始位元組比對失敗退出，未產生候選 BIN，之後已還原隔離副本。

隔離來源仍含不透明原始載體；嚴格連結仍缺 resident ROM。這些結果不證明完整來源重建、執行行為、硬體安全或可燒錄性。
