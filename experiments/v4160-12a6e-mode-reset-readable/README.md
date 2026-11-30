# v4.1.60 `0x12A6E` / `0x12AA0`：輸出模式重置輔助

`mode_reset.c`（僅離線結構化描述）。兩者都先呼叫重置 `0x1070A`，再依引數分流：

- `0x12A6E` `mode_set(flag)`：`flag` 為 0 時送出單一「啟用」項目（20 位元組結構，`[12]=1`、`[16..19]=1`，其餘 0）給 `0x18BA2`；否則走替代路徑 `0x16C72`。
- `0x12AA0` `mode_clear(flag)`：`flag` 為 0 時尾呼叫 `0x129C4`（全清 14 筆）；否則尾呼叫 `0x16DAC`。

`test.py`：以 `rv.py` 從各入口執行原始指令（被呼叫端為邊界），與獨立 Python 模型比對 60,000 組、四條路徑覆蓋：呼叫序列與「啟用」項目的 20 位元組結構一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-12a6e-mode-reset-readable/test.py
```
