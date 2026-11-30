# v4.1.60 `0x12D0E`：type-1「04 B5 62 00」命令處理

`cmd_b5_0.c`（僅離線結構化描述）。接收消費者對 type-1、樣式 `04 B5 62`、`buf[5]==0` 記錄的處理：

- `0x820C()`（確認）、`0x9454(buf[6])`（套用位元組 6）、`0x9B36(0)`（排程）。
- 兩次 `output_select`（`0x12ABE`）：先 `output_select(buf[11], {0,0}, 2)`，再 `output_select(buf[11]==2 ? 1 : 2, {1,0}, 2)`。

`test.py`：以 `rv.py` 從 `0x12C58` 驅動至此（佔用一格並設好 type-1 樣式與 `buf[5]=0`；驗證通過），與獨立 Python 模型比對 80,000 組：呼叫序列與引數（含 `output_select` 傳入的 2 位元組緩衝與選擇值）一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-12d0e-cmd-b5-0-readable/test.py
```
