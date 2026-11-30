# v4.1.60 `0x12828`：連線記錄更新

`record_update.c`（僅離線結構化描述）。由事件分派 case 6 配對到表記錄後進入：

- `+360(1047, 7, packet+1)`（推送屬性）、`+72(rec, 0, 43)`（清除配對到的 43 位元組記錄）、`0x130D6()`。
- 走訪 3 筆 slot（RAM `0x2000BFEC`）：handle 為 `0xFFFE`（空位）跳過；否則以 +60 比對 slot key 與 `packet[2..]`，相符時 `+380(slot.handle)`（通知／斷線）。
- `0x2000BFE0 = 0`、`0x10DCC()`（掃描）、`conn_request(4)`。

`test.py`：載入真實 ROM 跳躍表後，以 `rv.py` 從 `0x126A0` 驅動至此（`packet[0]=7`、case 6 配對；+60 回傳與 slot handle 控制路徑），與獨立 Python 模型比對 120,000 組：完整呼叫序列與引數（含 slot 迴圈的 +60／+380）、`0x2000BFE0`／`0x2000BFD8` 最終值一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-12828-record-update-readable/test.py
```
