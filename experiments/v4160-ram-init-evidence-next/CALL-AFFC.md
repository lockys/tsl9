# v4.1.60：相等分支至 0xaffc 呼叫

離線局部 RV32/RVC，小端；假設 BIN offset 0 映射 `0x8000`、存取成功且無非同步修改。原始 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` 長 76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`inspect` pin 全檔；`decode` 從 bytes 解碼並嚴格核對各欄位。

| PC | bytes | 指令 |
|---|---|---|
| aff6 | 03 45 44 00 | lbu a0,4(s0) |
| affa | 7d 89 | c.andi a0,31 |
| affc | ef f0 1f b8 | jal ra,0xab7c（偏移 -1152） |

獨立公式：`a0 = mem[(s0+4) mod 2^32] & 31`，`ra=0xb000`，PC=`0xab7c`，其餘暫存器不變。JAL 完成連結和 PC 計算即停止，不取指、不執行或假設被呼叫者。記憶體只讀一次，缺少地址報錯，byte 超界報錯。

## 前置 writer 串接

使用既有已 pin 的 `writer_af96.py` 解碼及執行 `0xaf84` 起前段；並非本實驗另行獨立解碼。獨立期望公式從原始共享 byte map 算出：先讀 `(s0+3) mod 2^32`，再讀 `0x2000bee7`；若前者高四位等於後者完整 byte，跳到 `0xaff6`，不寫入，接著讀 `(s0+4) mod 2^32` 並到達呼叫。否則寫高四位至 `0x2000bee7`，停於 `0xafa0`，**不執行相等分支**。測試核對兩種分支、完整 map、依序讀寫 trace 和前段可見結果；相等路徑以人工建立的暫存器狀態驗證後段結果，並非完整暫存器端到端串接。保留呼叫者的 map。

非別名例窮舉來源及舊值 256×256；另測來源或呼叫參數與目標地址別名、來源或參數位址跨 32-bit 邊界。別名由同一 map 決定，不能把同址 byte 當作獨立值。另測所有參數 byte、隨機初始暫存器及假想 PC 位移回繞（不代表固件可重定位）。每條指令每 bit 各自變造後直接呼叫 decoder、逐指令截斷及整檔身份錯誤均須拒絕。

```text
python -B -m unittest -v test_call_affc
python -B -O -m unittest -v test_call_affc
```

這是合成記憶體的有限模型，非設備觀測；不證明真實可達性、初始化、例外或中斷行為，也不推論 provider 語意或返回後行為。解碼與公式仍可能共享理解錯誤。
