# v4.1.60 `0x14B3A`／`0x14B50`：opcode 186 的兩個遠端分支

`cmd_186_far.c`（僅離線結構化描述）。完成 opcode 186 處理器的兩個遠端分支。

- `0x14B3A`（`frame[0]==1`）：呼叫 `0x12660()`，再 `send_dispatch(id, 186, frame, 1)`（`0x13E98`）。
- `0x14B50`（`val!=1` 分支）：僅在 `val==256` 且 `frame[255]==90` 時接受；`frame[255]!=90` 回覆 `send_byte_189(id, 0)`（`0x14A34` 尾段），`val!=256` 則無動作。接受時把 256 位元組訊框存入儲存紀錄 `*(gp+88)`（`+76` 複製），呼叫 `0x12EE6()`、`svc_control(1,0)`（`0x1264E`）、`arm_message2(id)`（`0x136D0`），並排程 `0x960E`（延遲 100）。

`test.py`：以 `rv.py` 從各入口執行原始指令（八個 provider／尾段設為邊界，預置 epilogue 返回位址），隨機化 id／訊框／值並偏置 `frame[255]==90`，與獨立模型比對共 40,000 組：`0x14B3A` 的呼叫序列、`0x14B50` 的值閘／哨符／儲存複製（含 256 位元組內容）與後續呼叫皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-14b3a-cmd-186-far-readable/test.py
```
