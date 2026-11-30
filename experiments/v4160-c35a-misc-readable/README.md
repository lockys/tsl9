# v4.1.60 `0xC35A..0xC472`：小函式與簡易 frame 分類

`misc.c`（僅離線結構化描述；RAM 區塊自 `0x2000BEFC` 起，另有 `BF18` last_k、`BF1C` 緩衝）：

- `0xC35A`：讀 `BF12`。`0xC364`：`BF10` 非 0 → `0xEF76(0)`；`BF12` 非 0 → `0xBD6E(0)`；`BF13` 非 0 → 清零。`0xC3AC`：`BF0E=50`，尾呼叫 `0x9454(1)`。`0xC3BE`：清零 28 bytes（`BEFC` 起）。
- `0xC3D4` `classify_small`：`msg[4]` bit6→71、bit7→72；否則 `msg[5]` bit0→73；否則 bit1→74，其餘 70；呼叫 `0xEBAC(code, 70, &BF1C)`；`msg[3]&3` 與 `BF18` 不同時更新、`0xE220(k==1?78:79, 1, 0)` 並尾呼叫 `0x13C4E`。`0xC462`：`BF18 == 1`。

`test.py`（`rv.py`；7 個邊界 stub）60,000 組隨機 RAM／frame，涵蓋 6 種進入點：事件序列與引數、回傳值與 32 bytes RAM 視窗最終內容皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xC472` 起（以 `msg[3]&3` 分流的下一個分類器）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-c35a-misc-readable/test.py
```
