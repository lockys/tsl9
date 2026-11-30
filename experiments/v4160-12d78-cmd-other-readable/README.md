# v4.1.60 `0x12D78`：接收消費者的「其他型別」處理

`cmd_other.c`（僅離線結構化描述）。接收佇列消費者（`0x12C58`）對型別不為 1 的記錄的處理：

- `cfg[4]`（`*(GP+84)` 指向的設定）bit3 設定時 → 此型別停用，跳過。
- `0x81AA()`（連線是否成立）為 0 → 跳過。
- 否則把記錄轉給 `0x14D2E` 處理；之後消費者迴圈繼續。

`test.py`：以 `rv.py` 從 `0x12C58` 驅動至此（佔用一格、型別非 1、驗證通過；`cfg[4]` 與 `0x81AA` 控制路徑，`0x14D2E` 為邊界），與獨立 Python 模型比對 100,000 組、三路徑（disabled／nolink／forward）覆蓋：呼叫序列與轉交的記錄前 6 位元組一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；`0x14D2E` 本體屬其自身函式。僅離線靜態分析。

```sh
python -I experiments/v4160-12d78-cmd-other-readable/test.py
```
