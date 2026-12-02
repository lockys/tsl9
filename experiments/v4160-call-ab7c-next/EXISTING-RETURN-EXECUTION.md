# 真實 ELF 呼叫後續段離線差分

`test_existing_return_execution.py` 複用既有 probe，從 manifest 固定雜湊的正式來源分別真編譯 C、C++，原位連結臨時 ELF，並比對固定身份 BIN 的 72 bytes；不執行設備，也不修改 BIN 或正式來源。先用 `test_existing_execution.execute` 從 ELF `0xab7c` 走到 `0xaba8` call 邊界，與 `/Od`、`/O2` 編譯的既有 projection 比較完整狀態和前段事件。邊界指令目標須為 `0x167a6`。

測試明確合成 JAL 寫入 `ra=0xabac`，在 callback 注入寄存器及共享 RAM 後假設返回 `0xabac`；**沒有執行或推測 callee 的行為**。獨立的有限指令執行器從真實 ELF 取指，逐步執行至 `0xabbe`，驗證該處確實為 `c.jr ra` 並停在執行前，不跳到 return target。與 `after_167a6.run` 比較全部 32 個寄存器、完整稀疏 RAM、PC、target、逐指令 PC 與 call/return/讀寫事件順序。callback 刻意改變 ra、sp、s0、s1 及其他寄存器和 saved slots；覆蓋 `0x2000bee8` 與各 saved slot 的 byte alias、32-bit 地址 wrap 及奇偶返回地址。

負向測試在臨時真實 ELF 副本中修改續段：`0xabb4` 的立即值變更導致 a0 不同，故拒絕同比較；`0xabbe` 變造使停止指令不再是 `c.jr ra`，以指定的 invalid ret 原因拒絕。這些變造不寫回原 ELF、BIN 或來源。結果僅證明有限投影與測試覆蓋範圍內的一致性，並非真實 callee 或設備行為。

在本目錄執行（Python 環境及工具路徑依既有 probe）：

```text
python -B -m unittest -v test_existing_return_execution
python -B -O -m unittest -v test_existing_return_execution
```
