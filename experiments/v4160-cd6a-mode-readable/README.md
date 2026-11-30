# v4.1.60 `0xCD6A..0xCEDC`：依預設值與 kind 的請求處理

`mode_pick.c`（僅離線結構化描述；RAM `0x2000BF2A..BF2C`＝`q`、`a`、`b`；以原始位址的 `goto` 標籤保留流程）：

- `0xCD6A` `mode_pick(kind, x, y)`：`r = 0x81EE()`。kind 為 0..10 且 `1630>>kind` 的 bit0 為 1（kind ∈ {1,2,3,4,6,9,10}）時：`a=0`，依 `y`（0／1／2）與 `r`、`x` 設定 `a`（值 2、4、6、8），再 `cdbc`：`a != 0` 時 `b=4`，且 `a ∈ {4, 8}` 時另呼叫 `0xA658()`、`0xFE6A(1)`。其他 kind：依 `y`、`r`、`x` 呼叫 `0xB6F4(6 或 7)`，`x` 非 0 的路徑再接 `0xA658`＋`0xFE6A(1)`。
- `0xCE88`：`(kind−1)&255 > 3` → `0xB6F4(16)`；否則 `q=1`。`0xCEAA`：清零 20 bytes（`BF24` 起）。`0xCEC0`：`0xEBAC(57+((msg[4]>>4)&7), 57, BF3C)`。

`test.py`（`rv.py`；5 個邊界 stub）80,000 組隨機 kind／參數／RAM，涵蓋 4 個進入點：事件序列與引數、3 bytes RAM 最終值皆與獨立 Python 模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xCEDC` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-cd6a-mode-readable/test.py
```
