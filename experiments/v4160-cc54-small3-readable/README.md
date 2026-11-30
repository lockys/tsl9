# v4.1.60 `0xCC54..0xCD6A`：poll／frame 狀態的小型旗標函式

`small3.c`（僅離線結構化描述；RAM `0x2000BF24` 起 `P[0]..P[8]`）：

- `0xCC54`：`P[0]=1`。`0xCC60`：`P[2]=1`、u16 @`BF28`＝768。`0xCC78`／`0xCC82`：寫／讀 `P[1]`（`BF25`）。`0xCD44`／`0xCD4E`：讀 `P[2]`（`BF26`）／`P[3]`（`BF27`）。`0xCD58`：`P[7]=a0`、`P[8]=a1`。
- `0xCC8C` `reset_all(v, refresh)`：`P[5]=0`、`0xC7AA(v)`（傳入原參數）、`v==0` 時 `P[1]=0`、`refresh` 非 0 → `0x9792(v)`，最後 `0x13D48(0)`。
- `0xCCC2` `maybe_reset`：`P[2]` 為真 → `reset_all(0,0)` 後尾呼叫 `0xF688(0,0)`；否則 `P[1]` 非 0 則清零。
- `0xCCF6` `toggle_p1`：`0x8202()==0` → `maybe_reset`；否則 `cfg[7]&48 == 16` 且 `(kind−1)&255 ≤ 3` 時翻轉 `P[1]`。

`test.py`（`rv.py`；4 個邊界 stub）60,000 組隨機設定／RAM／參數，涵蓋 10 個函式：事件序列與引數、回傳值、10 bytes RAM 最終內容皆與 Python 對應模型一致（`verification.json`）。第一次比對失敗原因為我誤以為 `0xCC8C` 以 0 呼叫 `0xC7AA`，原始碼其實沿用輸入參數，已更正。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xCD6A` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-cc54-small3-readable/test.py
```
