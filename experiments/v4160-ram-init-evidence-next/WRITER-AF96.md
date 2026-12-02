# v4.1.60：0xaf96 局部 byte writer

離線、局部靜態分析；假定 BIN file offset 0 映射到 `0x8000`，RV32 小端且每次存取成功，沒有非同步修改。固定原始 BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76,800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`inspect` 驗證全檔 pin；`decode` 逐欄位嚴格驗證以下 `[0xaf84,0xafa0)` 指令，不依賴 hash。

| PC | little-endian bytes | 完整語意 |
|---|---|---|
| af84 | 03 46 34 00 | lbu a2,3(s0) |
| af88 | 97 17 00 20 | auipc a5,0x20001；a5=0x2000bf88 |
| af8c | 83 c7 f7 f5 | lbu a5,-161(a5)；讀 0x2000bee7 |
| af90 | 11 82 | c.srli a2,4 |
| af92 | 63 82 c7 06 | beq a5,a2,0xaff6；偏移 +0x64 |
| af96 | 97 17 00 20 | auipc a5,0x20001；a5=0x2000bf96 |
| af9a | a3 88 c7 f4 | sb a2,-175(a5)；寫 0x2000bee7 |
| af9e | 0d 8a | c.andi a2,3；下一 PC 0xafa0 |

模型要求每次讀入的記憶體值是 0..255 的整數，否則拋出 `ValueError`；未讀取位置不檢查，缺少讀取位置則拋出 `KeyError`。兩次 byte 讀取的順序是 `(s0+3) mod 2^32`、`0x2000bee7`；比較的是來源 byte 的高四位和完整舊 byte，而非舊值低四位。相等時停在分支目的 `0xaff6`，不寫且不執行 andi；不同時先寫高四位，再做 andi，停在 `0xafa0`（未執行該處指令）。別名時兩次讀同一個 byte，模型保留真實次序。oracle 是獨立直接公式，並比較記憶體、順序 trace、PC、a2、a5；不以指令執行方式構造。

在此目錄執行：

```
python -B -m unittest -v test_writer_af96
python -B -O -m unittest -v test_writer_af96
```

測試涵蓋全部 256×256 來源及舊值、別名與 RV32 位址回繞、截斷及全檔 pin，以及每個指令 bit 單獨翻轉後直接呼叫 decoder。模型只描述局部成功存取，不模擬例外或裝置；不是實機觀察、不證明此區段可達、不是完整函式，也不證明後續最終值。沒有執行固件或連接設備。
