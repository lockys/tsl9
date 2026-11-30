# v4.1.60 `0xB730..0xB9CE`：frame 分類器（`msg[3]&3 == 0` 一半）

`classify_k0.c`（僅離線結構化描述）：`0xB730` 以 `msg[3]&3` 分流（0 → 本檔案；1 → `0xB9CE` 另行還原；其餘返回）。`k==0` 時：

1. `(msg[3]>>4)&1` 與 RAM `0x2000BEFC` 不同 → 更新並呼叫 `0xD53C()`。
2. 以 `0xECA8(slot, value, id_a, id_b, 2, 1)` 更新五個追蹤槽（`GP+201..205`）：值分別取自 `msg[9]&3`、`(msg[9]>>4)&3`、`msg[10]>>6`、`(msg[9]>>2)&3`，與由 `msg[10]`／`msg[9]` 組成的 0／1／2 選擇值；之後 `0xEDA6((msg[3]>>2)&1)`。
3. 結果碼寫入 `GP+200`：`msg[3]` bit3→55、bit2→56；否則依 `msg[7]`／`msg[8]` 兩位元欄位的第一個非 0 者→19..26。kind 7／8：`(msg[6]&192)==128` 時（`0xD052()!=2` 則翻轉 `0x2000BEFD`）結果為 15；其他 kind：依 `msg[4..6]` 的欄位模式覆寫為 35..42、27..30（無符合則保留上述碼）。

`test.py`（`rv.py`；5 個邊界 stub）80,000 組隨機 frame／kind／RAM／probe 回傳：事件序列與引數、`GP+200` 與兩個 RAM byte 最終值皆與 Python 對應模型一致；覆蓋 22 種結果碼（`verification.json`）。第一次實作曾誤把「已有碼就直接返回」，與原始流程（碼寫入後仍可被後續規則覆寫）不符，已更正。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`k==1` 一半（`0xB9CE..0xBD90`）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-b730-frame-classify-readable/test.py
```

## `msg[3]&3 == 1` 一半（`0xB9CE..0xBD8C`）

`classify_k1.c`：計算結果碼 `s1`（`GP+200` 非 0 時直接沿用），完成後尾呼叫 `0xEBAC(s1, 0, 0x2000BF04)`。

1. 依序檢查：`(msg[4]&192)==128`→4；`(msg[3]&24)==16`→2；`msg[5]`（取低 6 bits 有號）非 0 →`0xA04A`、`0x9F7A(0)`，結果 3（負）／1（正），輪詢旗標 `BF00` 為 0 且 `0xB664()` 時 `0xB67A(0)` 並送事件 44／43；否則 `msg[4]` 欄位→12／10；否則 `msg[6]`（有號 6 bits）非 0 → 負值先 `0x9FC8`，輪詢旗標 `BF01` 為 0 且 `0xB6A8()` 時 `0xB6BC(0)` 並送事件 46／45，結果 11／9，`0xB664()` 時 `0x181CE(msg[6] 有號值)`；否則 `msg[7]` 位元→51／52／53／54，或 `(msg[3]&96)==64` 時 `0x9FB2(0)`。
2. 依 kind 的尾段：kind 7／8 讀 u16 `msg[8..9]`（`&1280`→`0xA658`＋`0xFE6A(1)`；否則 `msg[9]` bit4→8、bit6→14、`w&64`→`0xA02E`），再 `0xED36((msg[9]>>4)&1)` 與兩個 2-bit 選擇欄位（`BEFE`／`BEFF`，值 2 時結果 5／13）；kind 為 5、6、9、10 時另有一套條件（結果 8／14／15、翻轉 `BEFD`）；其他 kind 只更新 `BEFE`／`BEFF` 並送 `0xE220(5或13, 2, 2)`，不做前述尾段。

`test_k1.py`（`rv.py` 增補 `bltz`；16 個邊界 stub 加 `0xEBAC` 結束點）120,000 組隨機 frame／kind／RAM／callee 回傳：事件序列與引數、結果碼、`BEFC..BEFF` 最終值皆與 Python 對應模型一致；覆蓋 19 種結果碼（`verification_k1.json`）。

```sh
python -I experiments/v4160-b730-frame-classify-readable/test_k1.py
```
