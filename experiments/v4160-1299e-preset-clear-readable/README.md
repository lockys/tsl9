# v4.1.60 `0x1299E` / `0x129C4`：預設載入與全清

`preset_clear.c`（僅離線結構化描述）：

- `0x1299E` `preset_load_process`：以 `0x19BF0` 把 ROM `0x19CA8` 的 96 位元組預設表複製到 stack 緩衝，再呼叫 `0x128FE`（前一批的 14 筆項目建立）處理。
- `0x129C4` `clear_14`：對 `0x18BA2` 送出 14 筆全為零的項目（索引 0..13、常數 1），即清除全部 14 個通道。

`test.py`：以 `rv.py` 從各入口執行原始指令（`0x19BF0`／`0x128FE`／`0x18BA2` 為邊界），與獨立 Python 模型比對：`0x1299E` 的 `load(buf,0x19CA8,96)`＋`build(buf,96)` 呼叫序列與引數一致；`0x129C4` 的 14 筆全零結構內容一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-1299e-preset-clear-readable/test.py
```
