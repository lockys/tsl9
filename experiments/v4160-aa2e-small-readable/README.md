# v4.1.60 `0xAA2E..0xAC78`：小型事件／旗標函式

`small.c`（僅離線結構化描述；T 區塊 `0x2000BEE0`：`+0` lock、`+2/+4/+6` 旗標、`+7/+8/+9` 數值；`GP+354` alt；`0x2000C268` u16 位元欄）：

- `0xAA2E`／`0xAA60`／`0xAAA0`（皆需 `cfg[4]&16`）：條件下 `0x17344(1,0)`；`AA60` 另 `timer_start(0xAA2E, 1, 1000, 0)`；`AAA0` 取消該計時器並 `0x17344(0,0)`。
- `0xAAD8`／`0xAAE2`／`0xAAF2`：清除 T 欄位（後兩者並送事件 156／154）；`0xAB02`：`0xB6F4(13)`。
- `0xAB08` `sm_track`：追蹤值改變時，新值非 0 → 首次送事件並取消計時器，新值為 0 → `timer_start(cb, 0, 1000, 0)`。
- `0xAB5E／AB68／AB72／ABF2／ABFC`：getter。`0xAB7C` `sm_set8(v)`：值改變時（啟用中）送事件 150（變小）或 151（變大）並回傳 1；`0xABC4`：lock 為 0 時以 `(msg[4]&31)−1` 呼叫它，成功則尾呼叫 `0x13C4E`。
- `0xAC0A` `sm_request(x)`：`GP+354==0` → `0xD05C(1,1,0)`（x＝0）或 `0xD05C(3, bit8?2:1, 0)`；否則啟用旗標與 x 不同時 `0xB6F4(13)`，x 非 0 且 bit8 為 1 則 `timer_start(0xAB02, 0, 300, 0)`。

`test.py`（`rv.py`；`0x8202／0x8440` 真實執行，其餘 7 個 callee 為邊界 stub）50,000 組隨機 RAM／設定／參數，涵蓋 14 種進入點：事件序列與引數、回傳值、T 區塊最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xAC78` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-aa2e-small-readable/test.py
```
