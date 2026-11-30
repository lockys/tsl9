# v4.1.60 `0x12E54`：256 位元組區塊快照與傳送

`snapshot_tx.c`（僅離線結構化描述）。以 +76 把 RAM `0x2000C494` 的 256 位元組區塊複製到區域緩衝，再交給傳送常式 `0x9C0A`（目標 `0x8077900`）。

`test.py`：以 `rv.py` 從 `0x12E54` 執行原始指令（+76 在驅動中實際複製，`0x9C0A` 為邊界），與獨立 Python 模型比對 20,000 組：傳送目標與送出的 256 位元組內容一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；`0x9C0A` 傳送本體屬其自身函式。僅離線靜態分析。

```sh
python -I experiments/v4160-12e54-snapshot-tx-readable/test.py
```
