# v4.1.60 `0xD3F6..0xD578`：frame 平均／配對解碼與小函式

`decode2.c`（僅離線結構化描述；RAM `0x2000BF5C` 起 12 bytes：`BF60` u16、`BF62` u16、`BF64`、`BF66` u16）：

- `0xD3F6` `avg_decode(msg)`：`msg[3]&3==0`：`v=(msg[5]+msg[6])>>1` 存入 `BF62`；`==1`：`v=(((msg[6]&15)<<8|msg[5]) + ((msg[4]&63)<<6|(msg[3]>>2)))>>1` 存入 `BF60`；有變動才尾呼叫 `0x13C4E`。`0xD468`／`0xD472`：讀 `BF60`／`BF62`。
- `0xD47C` `pair_decode(msg)`：`msg[8]==255` 時 `a=(msg[5]>>4)|((msg[6]&7)<<4)`，否則 `a=msg[9]&127`；`b=((msg[4]&3)<<8)|msg[3]`；與 `BF64`／`BF66` 不同則更新並 `0x13C4E`。`0xD4E0`／`0xD4EA`：讀 `BF64`／`BF66`。`0xD4F4`：清零 `BF5C` 起 12 bytes。
- `0xD50A`：`0xD052()==1` 時，`GP+354` 為 0 → `0xD05C(5, 10, 1)`；否則 `0x10022(1, 1)`。`0xD53C`：`0xBCEC()`（讀 `BEFC`）與 `GP+240` 一致性不同時，更新 `GP+241` 並 `0xE220(76／77, 1, 0)`。

`test.py`（`rv.py`；6 個邊界 stub）100,000 組隨機 RAM／frame／callee 回傳，涵蓋 9 個進入點，並刻意產生「不變更」路徑：事件序列與引數、回傳值、RAM 最終內容皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xD578` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-d3f6-decode2-readable/test.py
```
