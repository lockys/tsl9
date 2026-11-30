# v4.1.60 `0x19248`：暫存器對寫入

`reg_write.c`（僅離線結構化描述，中性暫存器寫入）。呼叫 `0x1919C()`，將 `(val>>16)&15` 寫入 MMIO 半字 `0x40002808`、`val&0xFFFF` 寫入 `0x4000280C`，再尾呼叫 `0x191AE()`。

`test.py`：以 `rv.py` 從 `0x19248` 執行原始指令（`0x1919C`／`0x191AE` 設為邊界），隨機化 `val`，與獨立模型比對 20,000 組：呼叫序列與兩個 MMIO 半字寫入皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析，未接觸硬體。

```sh
python -I experiments/v4160-19248-reg-write-readable/test.py
```
