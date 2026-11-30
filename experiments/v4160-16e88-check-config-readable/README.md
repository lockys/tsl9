# v4.1.60 `0x16E88`：檢查並配置

`check_config.c`（僅離線結構化描述）。呼叫 `0x16E0C()`；若回傳非 0 則立即回傳該值；否則對 `which` 執行固定 I/O 配置序列並回傳 0。序列：`send_poll(which, 128)`（`0x169DC`）；`io2(which, 42/41/40, …)`（`0x16A30`）；`act(which, 0/1)`（`0x16B50`）；`io2(which, 44/43, …)`。被 `0x16F00` 重試／提交處理器呼叫。

`test.py`：以 `rv.py` 從 `0x16E88` 執行原始指令（四個 provider 設為邊界），隨機化 `which` 與 check 回傳，與獨立模型比對 20,000 組：非零直接回傳、零時完整配置序列（8 步）與回傳 0 皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-16e88-check-config-readable/test.py
```
