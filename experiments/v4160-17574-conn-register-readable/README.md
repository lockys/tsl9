# v4.1.60 `0x17574`：連線註冊

`conn_register.c`（僅離線結構化描述）。將設定記入 RAM `0x2000C7A0` 狀態結構並通知 provider：設 `st[8]=50`、`st[9]=len+3`、字 `st[4]=extra`，把 `src` 的 `len` 位元組複製到 `st[13]`（`+76` 複製），再呼叫 provider `+512(conn)`、`+88(st[0], 2, 320)`、`+80(st[0], 1)`，恆回傳 0。

`test.py`：以 `rv.py` 從 `0x17574` 執行原始指令（複製與三個 provider 設為邊界），隨機化參數與來源，與獨立模型比對 10,000 組：三個狀態欄位寫入、複製落點與內容、三個 provider 呼叫參數與回傳 0 皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-17574-conn-register-readable/test.py
```
