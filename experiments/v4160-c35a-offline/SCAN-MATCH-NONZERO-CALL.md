# 90de 非零 payload 的局部呼叫邊界

`scan_match_nonzero_call.py` 沿用 `scan_match_prefix.code_from_bin` 固定原 BIN 長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` 和逐指令 bytes 身分驗證。90de 的 `82 97` 由小端指令欄位解碼為 RV32 C.JALR a5：讀取原 a5，目標清 bit 0，ra=90e0；其餘寄存器、RAM 和讀取事件不變，trace 加入 90de，然後**停在目標，不執行 provider**。未判斷目標可執行性、抓取指令或模擬後續 fault。目標 0 等亦只是合成邊界，不代表有效函式。

從 90cc 執行既有前綴，payload 為零則仍停於 90e0 而不執行呼叫。前綴缺頁或拒讀 fault 直接保留原 PC、寄存器、RAM、事件及 trace；指令身分不符亦 fault。模型不提供對齊或裝置記憶體語義。這是局部模型接合，輸入寄存器及 RAM 為合成狀態，不是完整 CPU 執行或實機保證。

測試使用獨立順序前綴 oracle 加上直接表述的呼叫規則，比較完整狀態；涵蓋奇偶、0、32 位極端目標，payload 與 provider 槽真正同址 alias（包括零 payload 繞過），非 alias 的兩次讀取各自每 byte 缺失／拒讀 fault，以及 BIN 與指令身分及解碼拒絕。指令身分 fault 以獨立前綴預期比較完整寄存器、RAM、事件及 trace，並確認 ra 尚未寫入。同址 alias 時兩次讀取使用相同靜態 RAM 和拒讀集合，缺失或拒讀會在第一次讀取即 fault；現行 backend 不支援依讀取次序注入，無法獨立觸發第二次讀取 fault。no-clear、wrong-source、link+4、clobber-a0 是實際改變執行語義的 mutants，分別核對確定的錯誤結果並與 oracle 區分。

```text
cd experiments/v4160-c35a-offline
python -B -m unittest -v test_scan_match_nonzero_call
python -B -O -m unittest -v test_scan_match_nonzero_call
```
