# v4.1.60 `0x12ABE` / `0x12AD0`：輸出選擇與預設選擇

`preset_select.c`（僅離線結構化描述）：

- `0x12ABE` `output_select(a0, a1, a2)`：`a0 != 0` → 尾呼叫 `0x16CC4(a0, a1, a2, 0)`；`a0 == 0` → 以呼叫端緩衝尾呼叫 `0x128FE(a1, a2)`（14 筆項目建立）。
- `0x12AD0` `preset_select(mode)`：
  - mode 0 → `0x1299E`（ROM `0x19CA8`，96 位元組預設）。
  - mode 1 → 載入 ROM `0x19D08`（94 位元組）→ `0x128FE`。
  - mode 2 → 載入 ROM `0x19D68`（106 位元組）→ `0x128FE`。
  - 其他 → 無動作。

備註：`0x12ABE` 的函式入口在 `0x12AA0` 的 `j 0x16DAC`（4 位元組）之後，`r2` 自動反組譯一度誤判為浮點指令；已依 linear.asm 的正確邊界重建。

`test.py`：以 `rv.py` 從各入口執行原始指令（被呼叫端為邊界），與獨立 Python 模型比對 60,000 組、六條路徑覆蓋：呼叫序列與引數（含 ROM 來源位址與長度）一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-12abe-preset-select-readable/test.py
```
