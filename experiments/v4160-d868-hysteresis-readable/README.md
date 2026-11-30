# v4.1.60 `0xD868..0xD956`：計時防彈跳與 kind 映射

`hysteresis.c`（僅離線結構化描述）：

- `0xD868` `debounce(x, y, state, t0)`：`x`＝保持秒數（0 停用）、`y`＝輸入。狀態 0（閒置）：`y` 為真 → 記錄 `now`、狀態 1；狀態 1（計時）：`y` 為 0 → 回到 0；否則 `now − t0 ≥ x*1000` 時進入狀態 2 並**回傳 `y`**（其餘情況回傳 0）；狀態 2（已觸發）：`y` 為 0 → 回到 0。
- `0xD8E2`：kind 非 7／8 時 `timer_start(cb, 0, 250, 0)`；一律回傳 3。
- `0xD90E(x, y)`：kind 非 7／8 → `timer_start(y, 0, 250, 0)` 回傳 3；kind 7／8：`x==1` → 6、`x==0` → 3、其他 → `2 + ((x−3)&255 > 1)`。

`test.py`（`rv.py` 增補 `sltu`；2 個邊界 stub）100,000 組隨機 kind／參數／狀態／時間差（含 32 位元邊界），涵蓋 3 個函式：事件序列與引數、回傳值、狀態與 `t0` 最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xD956` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-d868-hysteresis-readable/test.py
```
