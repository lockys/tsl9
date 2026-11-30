# v4.1.60 `0xB082..0xB220`：選擇器與 frame 小修飾

`small2.c`（僅離線結構化描述；GP 位元組 `192..195` ramp、`196` mode_req、`197` send_once、`198` step）：

- `0xB082` `sel_state`：`0xA968()`（狀態非 0）→ 2；否則 `0x8202()` → 1；否則 `T+9==2` → 3，其餘 0。`0xB0B0`：存 pending（`T+11`）。`0xB0BA`：清零 `T` 12 bytes。
- `0xB0D0` `ramp_step(a1)`：`a1&1` 時把 `GP+193..195` 中值 ≤2 者各加 1，回傳 `a1^1`；否則回傳 0（驗證時發現迴圈以 `a5[1]` 存取，涵蓋 193..195 而非 192..194，已更正）。
- `0xB0FC` `ramp_init`：清零 `GP+192` 起 4 bytes，`GP+193=3`，`GP+194/195=3`（u16 771），`GP+192=register(0xB0D0)`，尾呼叫 `*(0x4022C)(id, 1, 1600)`。
- `0xB14A` `frame_stamp`：`send_once` 為 1 時清除，`msg[3]=(msg[3]&~0x78)|0x48`、`msg[4]|=4`，再 `0x12A08`。
- `0xB176` `mode_request(v)`：`0xD052()!=1` → `0x9508(0)`；否則 `GP+196=GP+197=v`、v 為 0 時 `0xF666()`、`0x9792(v)`；最後 `0x13D48(0)`。`0xB1B0`：回傳 `GP+196`。
- `0xB1B6` `frame_step`：`step` 的 bit7 設定時清除 bit7；step≤1 → `msg[3]` 的位元 `[4:2]` 設為 step，step==2 → 設為 6；`msg[9]+=16`、`msg[10]=checksum(msg[0..6])`、`0x12A08`。

`test.py`（`rv.py`；`0xA968／0x8202` 真實執行，其餘 8 個 callee 為邊界 stub）40,000 組隨機 RAM／GP／frame／callee 回傳，涵蓋 9 種進入點：事件序列與引數、GP 位元組最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xB220` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-b082-small2-readable/test.py
```
