# v4.1.60 `0x147AE`／`0x147C6`：opcode 192 的 frame[0]==0／==1 遠端分支

`cmd_192_far.c`（僅離線結構化描述）。完成 opcode 192 處理器的兩個遠端分支。

- `0x147AE`（`frame[0]==0`）：`set_slot_flag(id, 0)`（`0x13BA6`）、`0x820C(0)`、`0x1074C(0)`。
- `0x147C6`（`frame[0]==1`）：`set_slot_flag(id, 2)`、`0x12A6E(0)`、`0x12A6E(1)`、`0x12A6E(2)`。

`test.py`：以 `rv.py` 從各入口執行原始指令（四個 provider 設為邊界，預置 epilogue 返回位址），隨機化 id，與獨立模型比對共 40,000 組：兩分支的呼叫序列與參數皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-147ae-cmd-192-far-readable/test.py
```
