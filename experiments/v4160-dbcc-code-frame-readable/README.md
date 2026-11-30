# v4.1.60 `0xDBCC..0xDEF2`：以待處理代碼改寫外送 frame（24 項跳躍表）

`code_frame.c`（僅離線結構化描述；RAM `BF6E` code、`BF6F..BF73` 五個選擇 byte、`BF80` cmd、`BF68` bit；跳躍表位於 ROM `0x1A0DC`）：

- `0xDBCC` `code_apply(msg)`：`code` 為 0 返回；1..24 經跳躍表改寫 `msg[3]` 高 3 bits、`msg[4]` 的三個欄位（`[2:0]`、`[5:3]`、`[7:6]`）與 `msg[5]` 低位元；之後 `code=0` 並 `0x12A08(msg)` 送出（代碼 >24 也會清除並送出）。
  - 代碼 1／4／7／10：以選擇 byte 呼叫 `0xD90E`（kind 7／8 → 類別值 6／3／2..3；其他 kind → 排 250 ticks 計時器呼叫 `0xD7A4／D7B0／D7BC／D7C8`，即把 code 設為 20..23 的函式）。
  - 代碼 3／6／9／12：`0xD8E2`（值 3，非 7／8 時排同樣的計時器）。
  - 代碼 2／5／8／11／13..15／18..23：寫入固定欄位值；16／17：依 `BF71` 類別值同時寫兩個或三個欄位；24：依 `BF73` 寫 `msg[5]` 的 `[3:1]`。
- `0xDE82(delay)`：`BF80` 非 0 時 `timer_start(0xD810, 0, delay, 0)`。`0xDEA0(v)`：`0x10402()` 非 0 → `0x9508(0)`；否則 `BF80=v`、`0xF822()` 為真 → `0xD810(0)`，否則 `0xF818(2)`，再 `0x9454(1)`。`0xDEE2`：讀 `BF68`；`0xDEEC`：`0xDEA0(25)`。

`test.py`（`rv.py`；`0xD90E／0xD8E2` 真實執行，8 個邊界 stub，跳躍表自 BIN 載入）120,000 組隨機 code／選擇 byte／kind／frame，涵蓋 5 個進入點與全部 24 種代碼（外加 0、25、26、200 等預設路徑）：事件序列與引數（含送出的 12 bytes）、RAM 與 frame 最終內容皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實，僅描述運算。`0xDEF2` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-dbcc-code-frame-readable/test.py
```
