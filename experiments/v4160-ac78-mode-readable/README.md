# v4.1.60 `0xAC78..0xAE0E`：模式請求分派與模式設定

`mode.c`（僅離線結構化描述；T 區塊 `0x2000BEE0`：`+0` lock、`+1` mode（亦為 `0x8202` 讀取的啟用旗標）、`+2` flag；`GP+354` alt、`GP+357` kind）：

- `0xAC78` `mode_dispatch(s0)`：需 `cfg4&6≠0`、`cfg4&32==0` 且 `0xD052()==4`；`s0`＝1／2／3 分別要求 `cfg4&6` 為 2／4／6。成立時：mode 為真 → 尾呼叫 `0xA664`；否則 `flag=1`、`timer_start(0xAAD8, 0, 2000, 0)`；`s0==1` 且 `GP+354==0` 時再 `0xAC0A(1)`，`0x10402()` 為真且 `(kind−1)&255 < 2` 且未 lock → `mode_set(1)`（`0xADB8`）。
- `0xAD48` `mode_set(v)`：mode 不變則返回；否則存值、送事件 `80 + (v==0)`；v 非 0 → `0xA024`，flag 為 1 則清 flag、取消 `0xAAD8`、`0xA664`，否則 `mode_dispatch(3)`，再 `0xAA60`；v 為 0 → `0xAAA0`；最後 `0x13D48(0)` 並尾呼叫 `0x13C4E`。
- `0xADD6` `mode_from_frame`：`kind−1` 範圍 ≥2 且未 lock 時，由 `msg[6]` 取位元設定 mode：**kind 7、8 取 bit 5（u16 載入後右移 5），其餘 kind 的原始路徑跳過右移、取 bit 0**（驗證時才發現，C 照實呈現）。

`test.py`（`rv.py`；`0x8202` 真實執行，其餘 12 個 callee 為邊界 stub）60,000 組隨機設定／RAM／回傳值，涵蓋 4 種進入點：事件序列與引數、T 區塊最終值皆與 Python 對應模型一致（`verification.json`）。第一次比對失敗原因為我誤認兩條路徑都右移 5，已更正。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xAE0E` 起（含 frame 改寫＋計數／checksum）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-ac78-mode-readable/test.py
```
