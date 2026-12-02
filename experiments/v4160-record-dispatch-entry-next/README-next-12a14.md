# v4.1.60：0x12a14 到下一個控制出口（離線）

以映像基址 `0x8000`，讀取既有 `README.md` 指定的實際 76800-byte BIN；完整 SHA-256 pin 為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。區間 `[0x12a14,0x12a26)` 的 bytes pin 為 `11e50357040085476311f7040145ef50cfff`，非把重建 source 視作原始證據。

| PC | 指令 | 效果 |
|---|---|---|
| 12a14 | c.bnez a0, 12a20 | 非零跳過 record 讀取 |
| 12a16 | lhu a4, 0(s0) | 一次有序 16-bit 零擴展讀 |
| 12a1a | c.li a5, 1 | a5 = 1 |
| 12a1c | bne a4, a5, 12a5e | 不等即退出，不呼叫 |
| 12a20 | c.li a0, 0 | a0 = 0 |
| 12a22 | jal ra, 821e | ra = 12a26，退出至 821e |

`next_12a14.c` 為 host C11/C++17 投影；狀態涵蓋 sp、s0、ra、gp、a0、a4、a5、pc，其餘暫存器不修改。非零分支不讀取，且 a4/a5 保留；零分支讀取後更新 a4/a5，拒絕時保留 a0/ra。模型在 JAL 的目標或 12a5e 停止，不執行 callee，也不執行出口指令。輸入 PC 假設為 12a14；callback 同步成功返回且不得修改 state 或非局部跳出。

測試中的 halfword callback 是單一有序交易，在共享稀疏 byte map 上以 little-endian 組合兩 byte；未設定的 byte 視為零。32-bit 位址包括第二 byte 均模 2^32；允許未對齊和跨邊界僅為數學模型，**不證明實機可成功，也不模擬未對齊例外、fault、MMIO 或中斷**。entry 的兩次 word store、getter 的 byte load 與本段 halfword load 使用同一記憶體，測試 stack、record 和 gp 的別名及寫入後讀取順序。

`test_next_12a14.py` 的有限 decoder 對受支持指令解出寄存器、立即數及目標，完整逐列比對 pin，拒絕截斷／未知編碼並偵測合法變造；不是通用 ISA decoder。另以解碼列直譯作 oracle，比較 C11/C++17 模型之狀態、事件及記憶體，含三個分支、隨機資料、wrap、直接非 byte a0。既有 entry 與 getter 各自也以 BIN pin/解碼驗證後串接；此為合成記憶體測試而非硬體或形式證明。

執行（Windows 既有 MSVC 設定；產物在系統暫存目錄）：

```
python experiments/v4160-record-dispatch-entry-next/test_next_12a14.py
python -O experiments/v4160-record-dispatch-entry-next/test_next_12a14.py
```

檢查不依賴 Python assert。不修改原 BIN、正式 source 或既有實驗檔。
