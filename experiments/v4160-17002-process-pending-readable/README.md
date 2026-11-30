# v4.1.60 `0x17002`：處理待辦動作位元

`process_pending.c`（僅離線結構化描述）。處理 `gp[360]` 的待辦動作位元：若 bit 0 設置則清除之、呼叫 `0x16B0A(1)`、清 `gp[361]`；接著（重讀 `gp[360]`）若 bit 1 設置則清除之、呼叫 `0x16B0A(2)`、清 `gp[362]`。填補高位址區未還原函式之一。

`test.py`：以 `rv.py` 從 `0x17002` 執行原始指令（`0x16B0A` 設為邊界，預置 epilogue 返回位址），**窮舉**全部 256 個旗標值，與獨立模型比對：呼叫序列、`gp[360]` 清位元、`gp[361]`／`gp[362]` 清除皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-17002-process-pending-readable/test.py
```
