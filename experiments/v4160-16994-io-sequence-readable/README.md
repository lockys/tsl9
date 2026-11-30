# v4.1.60 `0x16994`：I/O 暫存器序列

`io_sequence.c`（僅離線結構化描述，中性 MMIO 序列）。依 `which` 低兩位元寫入 MMIO 暫存器 `0x40010814`（bit0→16、bit1→1，兩者皆設時 bit1 的寫入在後），接著呼叫 `0x16896` 三次（引數 3、`param`、0），寫 17 至 MMIO 暫存器 `0x40010810`，並回傳最後一次 `0x16896(0)` 的結果。為 `0x16B0A` 所呼叫。

`test.py`：以 `rv.py` 從 `0x16994` 執行原始指令（`0x16896` 設為邊界並回饋受控串流），隨機化 `which`／`param`／回傳，與獨立模型比對 20,000 組：三次呼叫序列、回傳值、兩個 MMIO 暫存器寫入皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-16994-io-sequence-readable/test.py
```
