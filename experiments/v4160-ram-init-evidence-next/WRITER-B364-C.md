# b340..b372 portable C 投影

`writer_b364.c` 是離線 byte-addressed callback 模型，假設每次訪問成功；地址加法以 32 位元環繞。依序讀取 a0+6、+7、+8，計算 `(b6 >> 6) | (b7 << 2) | ((b8 & 1) << 10)`，然後依 low、high 次序讀取 `0x2000bef6` 的 little-endian 半字。相等返回 `ra & ~1`；否則依 low、high 次序寫入，返回 tail 目標 `0x13c4e`。來源與目的可 alias；來源讀取均發生在目的讀寫之前。

Python 固定 BIN decoder/interpreter 的事件是三個 byte 讀取、**一個半字讀取**，以及條件性的**一個半字寫入**。測試將每個半字事件按 little-endian 展開為兩個 callback，再比較順序、值與最終記憶體；這是抽象模型的映射，不聲稱實際硬體 bus 交易如此分解或具備原子性。比較亦覆蓋返回 PC；此投影不實作 ABI 或 tail 目標。

## 驗證

於此目錄執行（Windows 採現有 VS Build Tools，其他平台採 cc/c++）：

```
python -m unittest test_writer_b364_c
python -O -m unittest test_writer_b364_c
```

C11 和 C++17 均實際編譯並載入，使用 `writer_b364.inspect` 驗證固定 BIN 身分及指令，再與 `run`、獨立 `oracle` 對照。涵蓋 byte7 全 256 值、byte6 四種高位搭配低位邊界、byte8 bit 0 及其他位變化，各搭配相等和兩種不等舊半字；另測來源與目的 alias、32 位地址 wrap、奇偶返回地址。

四個臨時編譯 mutant 的明確見證（欄位 b6,b7,b8,old,ra）：

| mutant | 見證 |
|---|---|
| b6 右移 5 而非 6 | 64,0,0,0,0x1234 |
| b7 左移 1 而非 2 | 0,1,0,0,0x1234 |
| b8 遮罩 2 而非 1 | 0,0,1,0,0x1234 |
| 相等直接返回 ra | 0,0,0,0,0x1235 |

此為離線證據，不是實機測試、正式整合或 ABI 實作；不連接設備，也不修改原 BIN 或正式 source。
