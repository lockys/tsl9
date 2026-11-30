# v4.1.60 `0xD1B2..0xD3F6`：三段紀錄組裝與狀態小函式

`assemble.c`（僅離線結構化描述；RAM `0x2000BF48` 起 `V[0]` done、`V[1..]` 資料、`BF5C/BF5D` 狀態、`BF5E` pend、`BF5F` flag；`GP+236` 為段落計數）：

- `0xD1B2` `assemble(msg)`：`V[0]` 非 0 → 尾呼叫 `0x12AD0(1)`；否則依 `GP+236` 與 `msg[3]`（16／17／18）依序收集三段：複製 `msg+8` 的 3 bytes 到 `BF49`、`msg+4` 的 7 bytes 到 `BF4C`、`msg+4` 的 7 bytes 到 `BF53` 並設 `V[0]=1`；段落不符則 `GP+236=0`。`0xD272`：清零 19 bytes。
- `0xD288`：`msg[2..3]` bit10 變動時存到 `BF5D` 並 `0x13D48(0)`；`BF5C` 非 0 且 bit10 為 0 時，將 ROM（`0x1A0D8`）3 bytes 複製到 `msg+3` 並送出。`0xD2EE(v)`：`BF5C=v`、`0x9792((u16@BF5C)!=0)`、`0x13D48(0)`。`0xD314`／`0xD322`：u16@`BF5C` 非 0（後者左移 1）。
- `0xD332`：`msg[2..3]` bit14 變動時存到 `BF5F`、送事件 `102+(bit==0)`、`BF5C` 非 0 則 `0xD2EE(0)`、`0x13D48(0)`。`0xD378`：`BF5E` 非 0 時改寫 `msg[3]` 低 2 bits（值 2 時 `msg[6]|=0x80`）、清 `BF5E`，並連送兩次。`0xD3C6`：`0x9792(v)`、`BF5E=(v==0)+1`。`0xD3E8`：`BF5F != 0`。

`test.py`（`rv.py`；7 個邊界 stub，ROM 3 bytes 自 BIN 載入）100,000 組隨機 RAM／frame／參數，涵蓋 10 個函式：事件序列與引數、回傳值、RAM 與 frame 最終內容皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xD3F6` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-d1b2-assemble-readable/test.py
```
