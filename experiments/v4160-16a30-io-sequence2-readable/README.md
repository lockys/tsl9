# v4.1.60 `0x16A30`：I/O 暫存器序列（變體 2）

`io_sequence2.c`（僅離線結構化描述，中性 MMIO 序列）。`0x16994` 的姊妹函式：依 `which` 低兩位元寫 MMIO `0x40010814`（bit0→16、bit1→1，兩者皆設時 bit1 在後），呼叫 `0x16896` 三次（引數 `2`、`a1`、`a2`），寫 17 至 `0x40010810`，回傳最後一次呼叫結果。為 `0x16B0A` 的尾呼叫目標。

`test.py`：以 `rv.py` 從 `0x16A30` 執行原始指令（`0x16896` 設為邊界並回饋受控串流），隨機化 `which`／`a1`／`a2`／回傳，與獨立模型比對 20,000 組：三次呼叫序列、回傳值與兩個 MMIO 寫入皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-16a30-io-sequence2-readable/test.py
```
