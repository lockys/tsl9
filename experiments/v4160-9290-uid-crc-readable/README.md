# v4.1.60 `0x9290..0x93AA`：晶片識別碼讀取與 CRC-16 標籤檢查

`uid_crc.c` 以結構化方式還原五個函式（僅離線靜態描述）：

- `0x9290` `crc16_step(crc, byte)`：CRC-16/XMODEM（多項式 `0x1021`）逐 byte 步進，`crc ^= byte<<8` 後做 8 次移位。
- `0x92BA` `uid_read(out[14])`：14 bytes 識別碼＝自 `0x1FFFF7EC` 複製 8 bytes＋自 `0x1FFFF7E8` 複製 6 bytes（經 `*(0x4004C)`）。**兩個來源視窗在 `0x1FFFF7EC..7ED` 重疊**，驗證時以實際記憶體內容建立識別碼。
- `0x92F2` `uid_mismatch(buf, len)`：`len != 14` 回傳 1；否則與識別碼逐 byte 比較，相同回傳 0。
- `0x9334` `uid_crc()`：以 `0x5AA5` 為初值，對識別碼前 12 bytes 逐 byte：累加 8-bit 和 `sum`；`crc = step(crc, b)`、`step(crc, sum)`、`step(crc, crc&0xFF)`；回傳 16-bit CRC。
- `0x937E`：經 `0x9E84` 讀 `0x0807 7B00` 起的 8-byte 記錄，取其 byte2..3 的 u16 標籤，`GP+167 = (標籤 == uid_crc())`（`0x81AA` 回傳此旗標）。

`test.py`（`rv.py` 增補 `c.srli`；copy provider 以測試端的 memcpy 模擬）3,000 組隨機識別碼／緩衝／標籤：CRC 步進、讀取的 copy 序列與結果、14-byte 比對（含長度錯與單 bit 錯）、CRC 值、`GP+167` 旗標均與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；此標籤檢查的用途（綁定／授權）BIN 內未證實，只描述其運算。僅離線靜態分析，不嘗試繞過或偽造任何值。

```sh
python -I experiments/v4160-9290-uid-crc-readable/test.py
```
