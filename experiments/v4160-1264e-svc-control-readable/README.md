# v4.1.60 `0x1264E` / `0x12660`：服務控制輔助

`svc_control.c`（僅離線結構化描述）：

- `0x1264E` `svc_set_busy(a0, busy)`：`0x2000BFE0 = busy`；`a0` 非零 → 尾呼叫 `0x10DCC`（記錄表掃描），否則 → `0x11252`（包裝）。
- `0x12660` `svc_reset()`：`0x2000BFE0 = 1`、`0x10DCC()`、`0x2000BFC9 = 1`、`0x2000BFD3 = 0`，再尾呼叫 `+88(*0x2000BFC8, 4, 0x7D00)`。

`test.py`：以 `rv.py` 執行原始指令（`0x10DCC`／`0x11252`／+88 為邊界），與獨立 Python 模型比對 100,000 組、三條路徑（busy_scan／busy_wrap／reset）覆蓋：呼叫序列與引數、`0x2000BFE0/C9/D3` 最終值一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-1264e-svc-control-readable/test.py
```
