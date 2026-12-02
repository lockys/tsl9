# v4.1.60 record-dispatch entry：離線受限投影

範圍只到**第一個控制流邊界（包含 JAL）**，不是整個 dispatch：映像基址假設 `0x8000`，入口 `[0x12a08,0x12a14)`；檔案 offset `[0xaa08,0xaa14)`。原始 76800 bytes BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；12 bytes SHA-256 `334fb646955deca6721b1bf155c1f142412d996c8d5588da99be2831b0259996`。

| PC | 原始位元組 | 解碼 |
|---|---|---|
| 12a08 | 7971 | c.addi16sp sp, -48 |
| 12a0a | 22d4 | c.swsp s0, 40(sp) |
| 12a0c | 06d6 | c.swsp ra, 44(sp) |
| 12a0e | 2a84 | c.mv s0, a0 |
| 12a10 | ef50aff9 | jal ra, 0x81aa；連結 0x12a14 |

`entry.c` 是可於 host 執行的 C11/C++17 **模型**，不是韌體替代或 ABI 證明。callback 依序呈現兩個 4-byte store，地址及值採 32-bit modular arithmetic；呼叫者管理單一地址空間，因此可以保留合成的重疊、wraparound 或與其他概念區域的 alias。callback 須同步且正常返回，只能觀察／改變其記憶體模型，不能改變 state 或非局部跳出；投影不承諾 callback 中觀察到暫存器的中間狀態。模擬寫入按 little-endian byte 合成；不模擬 fault、MMIO、非對齊存取陷阱、中斷或 callee 副作用。隨機未對齊地址是數學模型壓力測試，不表示實機允許。

有限 decoder 從 BIN 實際位元組解碼四類指令，未知指令及截斷拒絕；明確比對完整解碼列。測試使用獨立解碼指令直譯模型，比較最終暫存器、跳轉目的地、有序事件和共享稀疏記憶體；包含截斷、非法 opcode、合法但被竄改指令負向測試及固定種子 1000 組。並未驗證 `0x81aa` 的行為、返回後 `0x12a14` 分支或任何硬體行為；亦非全 ISA decoder 或形式證明。

在本機 Windows、Python 及 VS 2022 BuildTools（`vcvars64.bat` 路徑見 `test.py`）執行：

```
python experiments/v4160-record-dispatch-entry-next/test.py
python -O experiments/v4160-record-dispatch-entry-next/test.py
```

兩種模式皆編譯並執行 C11 和 C++17 DLL，所有檢查不依賴 Python assert。編譯產物只放系統暫存目錄；Windows 可能暫時鎖定該目錄而留下空目錄。未連接設備，也不修改 BIN 或正式 source。
