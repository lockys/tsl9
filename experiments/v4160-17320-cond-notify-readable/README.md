# v4.1.60 `0x17320`：條件式通知

`cond_notify.c`（僅離線結構化描述）。若 `0x8440()` 非 0，尾呼叫 provider 槽 `+80`（`gp[365], 1`）；否則返回。

`test.py`：以 `rv.py` 從 `0x17320` 執行原始指令（`0x8440`／provider `+80` 設為邊界），隨機化 `gp[365]` 與查詢回傳，與獨立模型比對 20,000 組：兩分支皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-17320-cond-notify-readable/test.py
```
