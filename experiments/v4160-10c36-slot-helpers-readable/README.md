# v4.1.60 `0x10C36..0x10D9A`：slot 表／TLV 輔助與三個提供者表包裝

`slot_helpers.c`（僅離線結構化描述）。提供者函式表位於 RAM `0x40000`（已知：+76 copy、+104 free），以下以具名 callback 表示並記錄呼叫順序。

- `0x10C36` `slot_store`：在 RAM `0x2000BFEC` 的三筆 12 位元組記錄中，把 `val` 寫入 handle（+2，16 位元）等於 `key` 的那筆。
- `0x10D9A` `slot_find_free`：回傳第一筆 handle 等於 `0xFFFE`（空位標記）的索引（0..2），否則 3。
- `0x10CE0` `tlv_find`：掃描 TLV 緩衝區（每筆為 `[len][tag][value×(len-1)]`，間隔 len+1），找到 tag 相符者回傳 value 指標與長度（回 0），否則回 1；遇長度 0 或越界即停。
- `0x10C7A` `conn_param_apply`：組出 18 位元組控制緩衝區，依序呼叫提供者 +296（取封包）、+76（copy 2 位元組）、+268、+300。
- `0x10D30` `schedule_jitter`：`+368(cb, 0, +56() % 1000000)`（尾呼叫）。
- `0x10D60` `conn_cleanup`：RAM `0x2000BFDC` 的指標非空時，以其 handle（記錄 +32）呼叫 +380、+104（free），再清空指標。

`test.py`：以 `rv.py` 執行原始指令（提供者表指向邊界位址，記錄呼叫順序與引數；slot／TLV／記憶體操作以原始指令執行），與獨立 Python 模型比對 200,000 組、6 個入口全部覆蓋：提供者呼叫序列與引數（含 copy 的位元組內容、stack 相對位址）、回傳值、slot 表與 TLV 輸出欄位最終值皆一致（`verification.json`）。`rv.py` 新增 `remu`。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；提供者各槽的語意多為依角色推測；`0x10DCC` 起的連線表掃描留待後續。僅離線靜態分析。

```sh
python -I experiments/v4160-10c36-slot-helpers-readable/test.py
```
