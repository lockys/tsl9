# v4.1.60 `0x12BC8`：登記項目至 32 格表

`register_entry.c`（僅離線結構化描述）。把一筆項目登記進 RAM `0x2000C038` 的 32 格 12 位元組記錄表：

- 掃描找第一個 `handle == 0`（空）的記錄。
- 寫入 handle（+0，16 位元）、count（+2）、以 +76 複製 `count` 個 payload 位元組（+3）、flag（+11）。
- 32 格全滿時無動作。

`test.py`：以 `rv.py` 從 `0x12BC8` 執行原始指令（+76 在驅動中實際複製），與獨立 Python 模型比對 80,000 組（含隨機佔用與全滿）、兩路徑（reg／full）覆蓋：呼叫序列與引數、整張 384 位元組表最終值一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-12bc8-register-entry-readable/test.py
```
