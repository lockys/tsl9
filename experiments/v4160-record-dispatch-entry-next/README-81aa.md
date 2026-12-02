# 0x81aa 離線延伸

原 BIN 路徑及 76800-byte SHA-256 pin 同 `README.md`。在映像基址 `0x8000` 假設下，檔案 `[0x1aa,0x1b0)` 的六 bytes 經有限解碼及逐列核對：

| PC | bytes | RV32 解碼 |
|---|---|---|
| 0x81aa | 03 c5 71 0a | lbu a0, 167(gp) |
| 0x81ae | 82 80 | c.jr ra（jalr x0, 0(ra)） |

`getter_81aa.c` 是 C11/C++17 有界模型：以 32-bit 模數運算計算位址，從同步正常返回的 byte callback 零擴展讀值，返回 PC 為 `ra & ~1`；其餘列出的狀態不變。呼叫端負責合成記憶體，callback 不得修改 state 或非局部跳出；不模擬 fault、MMIO、中斷或硬體。獨立測試先驗完整 BIN pin、入口 span pin、解碼及負向輸入，再把既有 `entry.c` 和 getter 串接到同一稀疏 byte map，比較指令直譯結果、事件順序及全部記憶體。包含兩個保存 word 每個 byte 的別名、保存 s0 和 ra 各自覆蓋原 getter byte 的反例、隨機值、地址環繞和奇數返回地址。模型停在返回後 `0x12a14`，不執行其指令；直接 getter 測試也僅模擬指定 ra 的返回。不推論其他 ABI、實機或其他版本行為。

執行：

```
python experiments/v4160-record-dispatch-entry-next/test_81aa.py
python -O experiments/v4160-record-dispatch-entry-next/test_81aa.py
```

使用既有測試的 Windows MSVC 環境，編譯 C11 和 C++17，產物在系統暫存目錄；測試判斷不使用 Python assert。未接設備或修改原 BIN、正式 source、原實驗檔。
