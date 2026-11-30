# v4.1.60 `0xC94E..0xCC54`：以 ROM 位元組表驅動的 frame 更新

`frame_table.c`（僅離線結構化描述；以原始位址的 `goto` 標籤保留流程）。RAM `0x2000BF24` 起：`P[0]` flag_a、`P[6]` pend_hi、`P[7]` val、`P[8]` count；`GP+227` 為另一計數。ROM 表：`T1@0x19EB8`、`T2@0x19EC8`、`T5@0x19EA8`（以半位元組索引）、`T3@0x19ED8`、`T4@0x1A018`（以 `(idx<<4)+nibble` 索引）。

- **kind 為 6、9、10**：`P[8]` 為 0 返回；否則 `msg[4]=(msg[4]+1)&15`；`P[7]` 為 2／4 → `msg[3]=T2[nib]`、`msg[5]=0xE2`、`msg[6]=114`；為 6／8 → `T1[nib]`、`0xD6`、`109`；`P[8]--`，`0x12A08(msg)` 送出。
- **其他 kind**：`msg[4]` 高 2 bits 非 0 → `0xA02E()`；`P[6]` 非 0 → 寫入 `msg[4]` 高 2 bits；`P[8]` 非 0 → 以 `P[7]&15` 寫 `msg[5]` 低 nibble 並遞減；`0xC7E8(&changed)` 回傳 r：非 0 時，若 `cfg[7]&48==32` 等門檻成立 → `GP+227=15`，否則 `msg[4]` 的 `[5:4]` ＝ (r==1)<<1；為 0 時依 `msg[4]&48` 與 `GP+227` 做 0..15 的計數機。之後若 `P[0]` 與門檻成立或需改寫：`msg[4]` 設 `[5:4]=2`、nibble ＋1、`msg[3]=T5[nib]`；或在有 changed 時以 `T3`／`T4` 查表更新 `msg[3]`；最後送出。

`test.py`（`rv.py`；3 個邊界 stub，ROM 表自 BIN 載入）200,000 組隨機 RAM／設定／frame／callee 回傳，涵蓋兩條主路徑：事件序列、frame 與 RAM 最終內容皆與獨立 Python 模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實，僅描述運算。`0xCC54` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-c94e-frame-table-readable/test.py
```
