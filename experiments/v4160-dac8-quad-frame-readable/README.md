# v4.1.60 `0xDAC8..0xDBCC`：餵入四槽追蹤的 frame 入口

`quad_frame.c`（僅離線結構化描述）：

1. `0xD956(BF70, BF6B, msg[3]&15)` 與 `0xD956(BF72, BF6D, msg[3]>>4)`——**確認上一批的疑問：`pb` 指標即四槽陣列的第 1、3 槽（`BF6B`、`BF6D`）**，因此 `0xD956` 寫入後才判斷「四槽皆為 2／任一槽為 1」。
2. `0xECA8(GP+260, msg[3]&15, 116, 117, 1, 2)` 回傳真且 `cfg[1]&24 == 16` 時，依 `GP+260`（1／2）呼叫 `0x18232(5／6)`；再 `0xECA8(GP+261, msg[3]>>4, 124, 125, 1, 2)`。
3. `v = msg[10]&15` 存入 `BF73`；`v` 在 1..4 時 `bit=(v!=2)`，與 `BF69` 不同則更新、`0x13C4E`、送事件 `198+(bit==0)`。

`test.py`（`rv.py`；`0xD956`／`0xD76C` 真實執行，7 個邊界 stub）100,000 組隨機設定／RAM／frame：事件序列與引數、12 bytes RAM 與 `GP+257` 最終值皆與 Python 模型一致；其中 32,549 次「開始」、4,926 次「結束」事件，等同在指標別名情況下重新驗證了 `quad.c`（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xDBCC` 起（24 項跳躍表的 frame 改寫）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-dac8-quad-frame-readable/test.py
```
