# v4.1.60 `0xB220..0xB400`：逾時計時器與 frame 欄位解碼

`decode.c`（僅離線結構化描述；U 區塊 `0x2000BEEC`：`+4` deadline u32、`+8` b4、`+10` w6、`+12` w8、`+14` wa；GP `196` a、`198` step、`199` seq、`352` seq_at_4；`cfg[96]>>6` 選逾時表）：

- `0xB220` `step_advance`：`step = 0x80 | (((step&127)+1) % 3)`，`profile_set(1)`（`0x9454`）。`0xB242`：清零 `GP+196` 起 3 bytes。
- `0xB254` `timeout_cb`：`cfg[96]&192` 與 deadline 皆非 0 時清 deadline、取消 `0xB254` 與 `0xB29A` 兩個計時器。
- `0xB29A` `timeout_arm`：`0xF65C()` 與 `0xD3E8()` 皆為 0 時，`interval = {0,1,5,10}[cfg96>>6] × 60000`，`deadline = now + interval`，`timer_start(0xB254, 0, interval, 0)`。
- `0xB2FE` `seq_field`：以 `msg[3]&7` 與 `seq`（`GP+199`）追蹤序列（0＝歸零／解碼、5＝遞增、4＝在 seq==4 時解碼），解碼 11-bit 欄位 `(msg[6]>>6) | (msg[7]<<2) | ((msg[8]&1)<<10)`，變動時存 `w6` 並尾呼叫 `0x13C4E`。
- `0xB372`（`msg[8]`→b4）、`0xB390`（`((msg[4]&7)<<8)|msg[3]` 與 `((msg[8]&3)<<8)|msg[7]`→w8／wa）：變動時儲存並 `0x13C4E`。`0xB3DA／B3E4／B3EE／B3F8`：getter。

`test.py`（`rv.py` 增補有號 `rem`；provider 為 8 個邊界 stub）60,000 組隨機設定／RAM／frame／callee 回傳，涵蓋 11 種進入點：事件序列與引數、回傳值、U 區塊與 GP 位元組最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xB400` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-b220-decode-readable/test.py
```
