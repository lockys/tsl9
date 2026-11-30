# v4.1.60 `0xD956..0xDAC8`：四槽狀態追蹤與開／關事件

`quad.c`（僅離線結構化描述；RAM `BF6A..BF6D` 四個槽位元組、`BF68` bit、`GP+257` active；`cfg[6]` bit4 啟用 `0xFE1C` 輸出、bit7 為額外門檻）：

- `0xD956` `quad_update(pa, pb, v)`：`*pa=v`；`v` 不是 1／2 則返回；`*pb != v` 時更新並 `0x13C4E`。之後：
  - `0xD76C()` 為真（四槽皆為 2）且 `active`：清 `active`；`cfg6&16` 時（bit7 設定則需 `0xD052() != 2`）`0xFE1C(0)`；送事件 105。
  - 否則任一槽為 1 且未 `active`：設 `active`；`cfg6&16` → `0xFE1C(1)`；送事件 104；尾呼叫 `0xB254(0)`。
- `0xDA36(on)`：`cfg6` bit7 才動作；`on` → `0xFE1C(1)`；否則 `cfg6&16==0` 或四槽皆為 2 時 `0xFE1C(0)`。
- `0xDA74(msg)`：`msg[3]&7==0` 且欄位 `(msg[3]>>3)&15` 在 1..4 時，`bit=(欄位!=2)`；變動則 `0x13C4E` 並送事件 `196+(bit==0)`。

`test.py`（`rv.py`；`0xD76C` 真實執行，5 個邊界 stub）100,000 組隨機設定／RAM／frame／參數，涵蓋 3 個函式：事件序列與引數、RAM 最終值皆與 Python 對應模型一致（`verification.json`）。測試中 `pa`／`pb` 使用獨立位址；實際呼叫端（`0xDAC8`）傳入的指標與槽位元組的關係留待下批確認。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xDAC8` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-d956-quad-readable/test.py
```
