# v4.1.60 `0x1273E`：連線事件分派的 case 4 本體

`evt_case4.c`（僅離線結構化描述）。`0x126A0` 事件分派的子類型 4：

- `0x10D60`（清理）、`0x2000BFD8 = 0`。
- `(val-1) & 0xFF != 31` → 無動作返回。
- 否則掃 `*(GP+92)` 的 3×43 表，以 +64 找「使用中」記錄：
  - 找到 → 以 `0x10D9A` 找空連線槽；無空槽 → `conn_request(6)`，有空槽 → slot 設定（`0x12782`，後續批次）。
  - 都沒找到 → `conn_request(5)`。

`test.py`：載入真實 ROM 跳躍表後，以 `rv.py` 從 `0x126A0` 驅動（`packet[0]=5`；+64 回傳與 `val` 控制路徑；`0x10D9A` 以原始指令執行，`0x12782`／`conn_request` 為終點），與獨立 Python 模型比對 150,000 組、四條路徑（skip／noused／nofree／setup）覆蓋：呼叫序列與引數、`0x2000BFD8` 最終值一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；`0x12782` slot 設定與 case 6 本體屬後續批次。僅離線靜態分析。

```sh
python -I experiments/v4160-1273e-evt-case4-readable/test.py
```
