# v4.1.60 `0xD578..0xD69C`：雙旗標追蹤

`sensor.c`（僅離線結構化描述；GP 位元組 `237` latch、`240` cur、`241` rep；`cfg[9]&192` 為模式 64／128）：

- `0xD578` `sensor_update(v, s0)`：`cur != v` 時更新；模式 64 → `0xFDA6(v)`；接著 `0xD53C()`。`latch` 為 1：`cur` 為 0 時清 latch，模式 128 → `0xFDA6(0)`；`latch` 為 0：`cur && s0` 時設 latch，模式 128 → `0xFDA6(1)`，`0x10402()==0` → 事件 160。最後 `0xFDA0()==1` 且 `0x10402() <= 8` → 尾呼叫 `0xFDA6(0)`。
- `0xD632`：`v=(u16@msg[6]>>6)&1`、`s0=!(msg[8]<38)`；`0xD64A`：`v=(u16@msg[4]>>9)&1`、`s0=!(msg[6]<81)`；皆呼叫 `0xD578`。`0xD662`：讀 `GP+241`。`0xD668(on)`：`timer_start(0xD50A, 0, 500, 0)` 或取消。`0xD68A`：清零 `GP+240` 起 2 bytes。

`test.py`（`rv.py`；8 個邊界 stub）100,000 組隨機設定／RAM／frame／callee 回傳，涵蓋 6 個進入點：事件序列與引數、3 個 GP 位元組最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xD69C` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-d578-sensor-readable/test.py
```
