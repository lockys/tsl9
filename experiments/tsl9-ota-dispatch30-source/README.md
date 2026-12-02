# OTA dispatcher 兩個分支

`0x1482e..0x14848`（結尾不含）26 bytes 以架構指令重建：兩條路徑呼叫 `0x12a6e`，第二條另呼叫 `0x12aa0`，分別跳回 `0x1481a` 和 `0x14820`。依賴原 dispatcher 的暫存器與 frame，並非可獨立呼叫的函式；呼叫目標語意及硬體行為未由此證明。

`python scripts/verify-full-source-isolation.py --tool-dir <LLVM_BIN> --out <NEW_EXTERNAL_DIRECTORY>`：225 檔隔離建置通過；C 和 C++ 均檢查 relocation、原址連結與原始載體逐 byte 比對。兩個 76,800-byte 候選的 SHA-256 均為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。既有條件連結失敗控制通過；在隔離副本將第一個 `c.li a0, 1` 改成 `c.li a0, 3`，建置因原始位元組比對失敗而退出，沒有產生候選 BIN。隔離來源仍包含不透明原始載體；嚴格連結仍缺 resident ROM，未驗證硬體或可燒錄性。
