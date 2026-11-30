# v4.1.60 `0x14512`：opcode 208 處理器（5 路跳表）

`cmd_208.c`（僅離線結構化描述）。第二層 opcode 208 以 `frame[0]` 經 PC 相對跳表（基底 `0x1A6A4`）分 5 路（`>4` 無動作）：

- `0` → `set_slot_flag(id, 0)`（`0x13BA6`）、`selector(0)`（`0x12AD0`）。
- `1` → `set_slot_flag(id, 3)`、`selector(2)`。
- `2` → 處理區塊 `0x1454A`。
- `3` → 處理區塊 `0x1473E`。
- `4` → 處理區塊 `0x14748`。

cases 2/3/4 留待後續。

`test.py`：以 `rv.py` 從 `0x14512` 執行原始指令（預載韌體跳表字、`0x13BA6`／`0x12AD0` 與 cases 2/3/4 入口設為邊界，預置 epilogue 返回位址），**窮舉**全部 256 個 `frame[0]` 各 80 回合（共 20,480 組），與獨立模型比對：跳表分流與 cases 0／1 的呼叫序列皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-14512-cmd-208-readable/test.py
```
