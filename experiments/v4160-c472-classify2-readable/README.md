# v4.1.60 `0xC472..0xC67A`：第二個 frame 分類器與小改寫

`classify2.c`（僅離線結構化描述；GP 槽位 `216..218`、緩衝 `GP+208`）：

- `0xC472` `classify2(msg)`：依 `msg[3]&3` 分流。
  - **0**：`0xECA8(GP+216, msg[8]&3, 120, 121, 2, 1)` 回傳真且 `cfg[1]&24 == 8` 時，依槽 `GP+216`（1／2）呼叫 `0x18232(5／6)`；再更新槽 `GP+217`（`(msg[8]>>2)&3`，ID 128／129）與 `GP+218`（`msg[8]>>6`，ID 136／137）。
  - **1**：結果碼依欄位優先序（`msg[7]`、`msg[6]`、`msg[8]`、`msg[3]`、`msg[4]`、`msg[5]` 的 2-bit 欄位）取 19..26、43..50、31..34，無符合為 0，尾呼叫 `0xEBAC(code, 0, GP+208)`。
- `0xC60E` `rewrite_k0(msg)`（`msg[3]&3 == 0` 才處理）：`cfg[10]&4` 且 `(msg[8]&15)==9` → `msg[8]` 低 2 bits 設 2；`cfg[10]&8`、`(byte@0x2000C22E & 12)==8` 且 `(msg[8]&192)==64` → `msg[8]` 高 2 bits 設 2；有改動時 `0x12A08(msg)` 送出。

`test.py`（`rv.py`；4 個邊界 stub）120,000 組隨機設定／GP／frame：事件序列與引數、frame 最終內容皆與 Python 對應模型一致；覆蓋 21 種結果碼（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xC67A` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-c472-classify2-readable/test.py
```
