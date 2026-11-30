# v4.1.60 `0xA4EE..0xA6D8`：輪詢控制器

`poll_ctl.c`（僅離線結構化描述）控制 [`select.c`](../v4160-a38e-select-readable/README.md) 的 `0xA3CC` 輪詢。狀態 `S`（`0x2000BED0` 區塊：`+0` latch、`+1` state 0 閒置／1 停止／2 待命／3 執行、`+3` code_in）與 `GP+353`、`GP+357`（kind）、`cfg[4]`、`cfg[6]`：

- `0xA4EE pc_event(x)`：
  - `x` 不是 1／2：state 為 2 時，`0xA38E` 就緒→state 3、`timer_start(0xA3CC, 0, ((cfg6>>1)&7)*1000+100, 0)`，不就緒→state 1。
  - `x` 為 1／2 且 `0x8202` 為 0：state 為 3 時降為 2 並取消 `0xA3CC`。
  - `x` 為 1／2 且啟用：latch 為 1 時清除，依 `cfg[4]` 的位元 `6`／`32` 決定（`32` 設定時需 `cfg4&6==0` 且 `GP+353`；否則需 `cfg4&6`、state 非 0、`GP+353==0`，並降為待命＋取消計時器），再要求 `(kind−1)&255 ≤ 3`，存 `code_in` 並 `timer_start(0xA4CC, 0, 500, 0)`；latch 為 0 時需 `cfg4&38 == 32`、`GP+353`、`0x8440`，存 `code_in`，`timer_start(0xA4D8, 0, 500, 0)`。
- `0xA658`：latch＝1。`0xA664`：`cfg4&6` 且 `(cfg4&32)|state == 0` 時 state＝1、取消計時器、`0x13D48(0)`。`0xA6AA`：state 非 0 時 state＝0、取消計時器、`0x13D48(0)`。

`test.py`（`rv.py`；`0x8202／8440／A38E` 真實執行，`0xABF2` 與計時器／通知為邊界 stub）30,000 組隨機設定／RAM 位元組／事件碼（含 32 位元隨機值）：事件序列與引數、S 區塊最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xA6D8` 起（含 12-byte frame 欄位比較）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-a4ee-poll-ctl-readable/test.py
```
