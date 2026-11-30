# v4.1.60 `0x127EE`：連線事件分派的 case 6 本體

`evt_case6.c`（僅離線結構化描述）。`0x126A0` 事件分派的子類型 6：

- `0x10D60`（清理）、`0x2000BFD8 = 0`。
- `(val-1) & 0xFF != 7` → 無動作返回。
- 否則掃 `*(GP+92)` 的 3×43 表，以 +60 比對該筆 `+3` 起 6 位元組與 `packet[2..]`：
  - 相符 → 記錄更新本體（`0x12828`，後續批次）。
  - 都不符 → 無動作返回。

`test.py`：載入真實 ROM 跳躍表後，以 `rv.py` 從 `0x126A0` 驅動（`packet[0]=7`；+60 回傳與 `val` 控制路徑；`0x12828` 為終點），與獨立 Python 模型比對 150,000 組、三條路徑（skip／nomatch／update）覆蓋：呼叫序列與引數、`0x2000BFD8` 最終值一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；`0x12828` 記錄更新本體屬後續批次。僅離線靜態分析。

```sh
python -I experiments/v4160-127ee-evt-case6-readable/test.py
```
