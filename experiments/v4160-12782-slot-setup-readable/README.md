# v4.1.60 `0x12782`：新連線記錄設定

`slot_setup.c`（僅離線結構化描述）。由事件分派 case 4 的「有空連線槽」路徑進入：

- `+360(1047, 7, packet+1)`（推送屬性）。
- `rec = +112(48)`（配置 48 位元組記錄），存於 `0x2000BFDC`；配置失敗即返回。
- `+72(rec, 0, 48)`（清零）、`rec[32..33]=0xFFFE`、`rec[0]=packet[1]`、`+76(rec+1, packet+2, 6)`、`+76(rec+7, packet+8, 24)`。
- `conn_request(0)`（`0x10E82`，一般呼叫）、`0x2000BFE0=1`、尾呼叫 `0x10DCC`（掃描）。

`test.py`：以 `rv.py` 從 `0x126A0` 驅動至此路徑（+112 回傳控制），與獨立 Python 模型比對 80,000 組、兩路徑（ok／noalloc）覆蓋：呼叫序列與引數、`0x2000BFDC`／`rec` 欄位／`0x2000BFE0` 最終值一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-12782-slot-setup-readable/test.py
```
