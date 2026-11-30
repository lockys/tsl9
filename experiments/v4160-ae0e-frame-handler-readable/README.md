# v4.1.60 `0xAE0E..0xB082`：12-byte frame 處理器與包裝函式

`frame_handler.c`（僅離線結構化描述；T 區塊 `0x2000BEE0`：`+0` lock、`+1` mode、`+3/+4`、`+5/+6` 兩組追蹤用 slot／once、`+7` hi_prev、`+9` sel、`+10` flag_a、`+11` pending；`GP+184` since、`GP+188/189` burst／burst_val）：

1. `lock=1`；`sel = msg[3]&15` 變動時 `mode_set((sel−3) <u 4)`（`0xAD48`）。
2. `msg[0..1]==921` 且 `msg[11]==1`：複製 frame；mode 為 0 → 清 `since`；否則記錄起始 tick，若 `(f[8]&60)==16`、`0x81DE` 位元 1 與 `0x8440` 成立且距起始 ≤ 11999，將 `f[8]` 欄位改為 `4`。`pending` 非 0 → 載入 burst（6 次，值 `pending+3`）；burst 進行中則以 `burst_val` 覆寫 `f[8]` 欄位並遞減。需要送出（burst 進行或 gate 結果為真）時：`f[9]` 高 nibble＋1（循環計數）、`f[10]=checksum(f[0..6])`（`0xED00`）、`0x12A08(f)`。
3. 共同尾段：`((msg[8]>>2)+13)&15 > 4` 時若 `flag_a` 則送事件 157 並清除；否則 `0xAA2E`、`0x17320`，`flag_a` 未設則設定並送事件 152。`hi=msg[3]>>4` 變動時以 `0xAB08` 追蹤兩個欄位（事件 153／155、計時器 `0xAAF2`／`0xAAE2`）。最後 `0xAB7C(msg[4]&31)` 回傳真或前面有變動則 `0x13C4E`。
- `0xB036`／`0xB05C`：`0x1069E()` 為真時 `0x820C(1／2)` 後呼叫本處理器。

`test.py`（`rv.py`；`0x81DE／0x8440` 真實執行，其餘 13 個 callee 為邊界 stub）60,000 組隨機設定／RAM 狀態／frame／tick 序列／callee 回傳，涵蓋處理器與兩個包裝函式；其中 27,659 次送出 frame。事件序列與引數（含送出的 12 bytes）、T 區塊、`GP+184/188` 最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實，只描述運算，不含使用指引。`0xB082` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-ae0e-frame-handler-readable/test.py
```
