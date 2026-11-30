# v4.1.60 `0xA6D8..0xAA2E`：12-byte frame 欄位解碼與事件送出

`frame_events.c`（僅離線結構化描述）：S 區塊（`0x2000BED0`）欄位 `+6` f_a（`msg[3]&3`）、`+7` f_b（`(msg[3]>>2)&3`）、`+8` flag（`(msg[7]>>2)&1`）、`+9` f_c（`(msg[7]>>4)&3`）、`+10` f_e（`(msg[7]>>6)&1`）、`+11` f_d（`msg[7]&1`）、`+12` hi（`msg[3]>>4`）、`+4` stage_a、`+5` stage_b，另有 `GP+181` 連結狀態、`GP+357` kind。

- `0xA6D8` `frame_events(msg)`：欄位變動時更新並呼叫 `0x13C4E`；flag 變動時（`0xCD44()` 為 0 則）送事件 `84/85`，再 `0x13C4E`；`GP+181`（0／1／2）依 `0xFD64()==1` 與 hi 切換（回到 0 時呼叫 `0xFD5E(0)`）；`stage_a`／`stage_b` 狀態機依 `(f_a−1)&255`、`(f_b−1)&255`（≤1 即欄位值 1..2）送事件 `94/95/96-97/106/107/108/109`，呼叫輪詢控制器 `0xA4EE(0/1/2)`，stage_a 為 1 時 `timer_start(0xA4CC, 0, kind∈{5,10}?450:250, 0)`；最後尾呼叫 `0x179FC(f_a, f_b)`。
- 小函式：`0xA968`（state≠0）、`0xA976`（欄位打包 byte）、`0xA9BC`（`f_a==2` 與 `f_b==2` 兩位元）、`0xA9DE`（hi）、`0xA9E8`（自 `0x2000C272` 的 u16 取 `[5:4]`／`[13:12]` 兩個 2-bit 欄位，回傳 0／1／2）、`0xAA18`（清零 13 bytes）。

`test.py`（`rv.py`；`0x8202` 真實執行，其餘 10 個 callee 為邊界 stub）60,000 組隨機 S 區塊／frame／kind／callee 回傳／`GP+181`：事件序列與引數、S 區塊 13 bytes 與 `GP+181` 最終值、各 getter 回傳值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位與事件代碼的實體意義未由 BIN 證實，僅描述運算。`0xAA2E` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-a6d8-frame-events-readable/test.py
```
