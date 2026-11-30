# v4.1.60 `0x14A56`／`0x14A24`：opcode 165 處理器與共用失敗尾段

`cmd_165_fail.c`（僅離線結構化描述）。

- opcode 165（`0x14A56`）：以 `0x92F2(frame, val&0xFF)` 驗證；有效則以 `0x9124` 排程兩個回呼（`0x8E18` 延遲 100、`0x99E8` 延遲 200），再回覆 `send_byte(id, 165, 1)`（`0x13F66`）。
- `command_fail`（`0x14A24`）：多個處理器共用的失敗尾段——呼叫 `0x94EE(0x9508, 0, 1)`，再回覆 `send_byte_189(id, 0)`（`0x13F7E`，通道 189）。

`test.py`：以 `rv.py` 從各入口執行原始指令（六個 provider 設為邊界，預置 epilogue 返回位址），隨機化 id／值／驗證回傳，與獨立模型比對共 40,000 組：165 的驗證與有效路徑（兩排程＋回覆）、失敗尾段的呼叫序列皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-14a56-cmd-165-fail-readable/test.py
```
