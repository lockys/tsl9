# v4.1.60：0x821e 返回後至下一邊界

離線模型從 `0x12a26` 開始，假定此前 0x821e 已返回；以 BIN 基址 `0x8000`，固定長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`test_after_821e.py` 的有限 decoder 是逐條**精確 opcode 白名單**，每條明確附上操作數與目標；不是一般 ISA 解碼器，也不能將手寫表視為獨立語義證明。兩段 `[12a26,12a50)`、`[12a5e,12a6c)` 的各指令均核對；`12a50..12a5d` 位於間接呼叫之後，不在本次範圍。

| 條件 | 邊界及之前的操作 |
|---|---|
| a0 = 0 | 依序讀取 4 bytes `[sp+44]` 到 ra、`[sp+40]` 到 s0；sp += 48；`ret` 至 ra & ~1 |
| a0 != 0，`[s0+11]` != 0 | 先讀該 byte；a0=s0；JAL 至 `16b7c`，ra=`12a6c` |
| a0 != 0，`[s0+11]` = 0 | 再依序讀 `[s0]` 2 bytes、`[s0+2]` 1 byte；寫 2 bytes 0 至 `[sp+20]`、4 bytes 至 `[sp+12]`、1 byte 至 `[sp+22]`；讀 4 bytes `[0x4004c]`；a1=s0+3、a0=sp+23；JALR 至讀出值 & ~1，ra=`12a50` |

`after_821e.c` 是 callback host 投影；callback `write=0` 讀、`write=1` 寫；每次呼叫為一個有序交易，測試使用 little-endian byte-addressed 共享稀疏記憶體、32-bit 地址及運算 wrap。測試刻意使用 stack/record/指標位置 alias、未對齊及環繞地址；它們只是合成模型，不宣稱硬體容許。callback 必須同步正常返回，不能改寫 state 或非局部跳出；寫入的返回值忽略。state 未列出的暫存器不在模型觀察範圍。

測試以白名單指令逐條直譯作 oracle，對 C11/C++17 兩種編譯比較完整投影 state、有序記憶體事件及最終記憶體；固定種子 3000 組含三分支、alias/wrap。逐指令 byte 變造與截斷必須拒絕；另有 stack restore 語義負向測例。白名單、oracle 與模型都由人指定，差分不排除共同錯誤，不是形式證明；變造測試並非涵蓋所有合法替代指令。前段及 0x821e 本身另見 `README-next-12a14.md`、`README-predicate-821e.md`；本測試不串接或重新證明它們。

```text
python experiments/v4160-record-dispatch-entry-next/test_after_821e.py
python -O experiments/v4160-record-dispatch-entry-next/test_after_821e.py
```

本機 Windows VS BuildTools 下兩種模式均通過，編譯檔在臨時目錄；`vcvars64.bat` 輸出缺少 `vswhere.exe` 警告，但 cl 編譯、連結與測試成功。無 Python assert。未執行韌體、未連設備；不證明任一 callee、呼叫慣例 ABI、MMIO/fault、中斷、真實記憶體映射或實機行為。
