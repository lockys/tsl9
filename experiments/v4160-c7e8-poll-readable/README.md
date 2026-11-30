# v4.1.60 `0xC7E8..0xC94E`：輪詢步進與 frame 回報

`poll.c`（僅離線結構化描述；RAM `0x2000BF25..BF29`：`armed_b`、`armed_a`、`seen`、`rot`、`hold`）：

- `0xC7E8` `poll_step(out)`：`armed_a` 為 0 時，`armed_b` 為真則 `*out=1` 並回傳 1，否則回傳 0。`armed_a` 為真時：以 `cfg[1]&3`（0 → 模數 2，否則 `n+1`）循環遞增 `rot`；`cfg[1]&4` 且 `0x8202()==0` 時讀第 8 筆記錄，`buf[2]!=0` 則 `0xFAF8((rot!=0)+1)`、`0xFA7C(buf)`。`rot!=0` 回傳 2；否則回傳 1，並在 `hold` 非 0 時遞減、歸零時 `0xC7AA(0)`；`*out=1`。
- `0xC8A2` `poll_frame(msg)`：`seen` 為 0 時以 `msg[5] ? (msg[6]==112) : 0` 設定；kind 為 6、9、10 時，`(msg[6]&3)` 為 1 或 2 → `0xA658()`＋`0xFE6A(1)`；其他 kind：`0xEBAC(67+((msg[4]>>4)&3), 67, BF30)`，`msg[5]&15` 非 0 → `0xA658`＋`0xFE6A(1)`，再 `0xED36((msg[4]>>4)&3)`。

`test.py`（`rv.py`；9 個邊界 stub）80,000 組隨機設定／RAM／frame，涵蓋兩個函式：事件序列與引數、回傳值、`*out` 與 5 個狀態位元組最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xC94E` 起（含 jump table 的下一個 frame 處理）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-c7e8-poll-readable/test.py
```
