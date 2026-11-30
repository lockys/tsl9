# v4.1.60 `0x1473E`／`0x14748`：opcode 208 的 case 3／case 4

`cmd_208_cases34.c`（僅離線結構化描述）。opcode 208 跳表的兩個案例。

- case 3（`0x1473E`）：`set_slot_flag(id, 4)`（`0x13BA6`）。
- case 4（`0x14748`）：`set_slot_flag(id, 3)`；僅在待清除旗標 `table[0]`（`0x2000C794`）為 0 時建構並送出狀態訊框（建構器 `0x1475C`，後續還原）；旗標已設則不再動作。

`test.py`：以 `rv.py` 從各入口執行原始指令（`0x13BA6` 與建構器入口設為邊界，預置 epilogue 返回位址），隨機化 id 與旗標，與獨立模型比對共 40,000 組：case 3 的設旗標、case 4 的設旗標與旗標閘分流皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-1473e-cmd-208-cases34-readable/test.py
```
