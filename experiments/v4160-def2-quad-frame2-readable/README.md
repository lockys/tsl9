# v4.1.60 `0xDEF2..0xE0BA`：四槽追蹤的第二個 frame 入口與小函式

`quad_frame2.c`（僅離線結構化描述）：

- `0xDEF2` `quad_frame2(msg)`：
  1. `lo=msg[3]&15`：`lo==1` 時 `y` 取 u16 `msg[4..5]` 的 bit4（kind 7／8）或 `(w&260)!=0`（其他 kind）；`0xD868((cfg[5]>>2)&7, y, BF74, BF78)` 觸發 → `0xDEEC()`（請求指令 25）。
  2. `hi=msg[3]&240`：`hi==16` 時 `y` 取 bit5（kind 7／8）或 bit3；`0xD868(cfg[5]>>5, y, BF75, BF7C)` 觸發 → `0xD3C6(!flag)`（`flag`＝`0xD3E8()`）。
  3. `0xD956(BF6F, BF6A, lo)`、`0xD956(BF71, BF6C, msg[3]>>4)`（四槽陣列的第 0、2 槽），再 `0xECA8(GP+258, lo, 114, 115, 1, 2)` 與 `0xECA8(GP+259, msg[3]>>4, 122, 123, 1, 2)`。
- `0xE038`：讀 `BF69`；`0xE042`：`0xDEA0(24)`；`0xE048`：`BF80=26` 後 `0xD810(0)`；`0xE058`：四槽「等於 1」的位元遮罩（bit0＝槽 0、bit1＝槽 2、bit2＝槽 1、bit3＝槽 3）；`0xE0A4`：清零 `BF68` 起 28 bytes。

`test.py`（`rv.py`；`0xD868／0xD956／0xD76C／0xD3E8` 真實執行，12 個邊界 stub）120,000 組隨機設定／RAM／frame／時間，涵蓋 6 個進入點；防彈跳觸發 4,631 次：事件序列與引數、28 bytes RAM 與 `GP+257` 最終值皆與 Python 模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xE0BA` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-def2-quad-frame2-readable/test.py
```
