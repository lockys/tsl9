# v4.1.60 `0x12B24`：輸出效果／模式選擇

`effect_select.c`（僅離線結構化描述）。先 `0x1070A`（重置）、`0x129C4`（全清）、`0x12AA0(1)`、`0x12AA0(2)`，再依 `mode`（0..6，經 ROM `0x1A680` 跳躍表）建立一組預設項目：

- mode 0：常數 `0x3E90334` → `0x128FE(buf, 4)`。
- mode 1：`0x1299E`、`0x16DD4(1)`、`0x16DD4(2)`。
- mode 2／3：常數 `0x21C00A9` → `0x128FE(buf, 4)`。
- mode 4：`GP+112..117` 的 6 位元組 → `0x128FE(buf, 6)`。
- mode 5：`GP+120..125` 的 6 位元組 → `0x128FE(buf, 6)`。
- mode 6：常數 `0x4980A9` → `0x128FE(buf, 4)`。
- 其他（>6）：無動作。

`test.py`：載入真實 ROM 跳躍表後，以 `rv.py` 從 `0x12B24` 執行原始指令（被呼叫端為邊界，`0x128FE` 記錄緩衝內容），與獨立 Python 模型比對 80,000 組、七條路徑覆蓋：前置呼叫序列、各 mode 的緩衝內容與長度一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-12b24-effect-select-readable/test.py
```
