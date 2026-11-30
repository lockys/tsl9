# v4.1.60 `0x13E98`：傳送派發（有 payload 則複製後送，否則直送）

`send_dispatch.c`（僅離線結構化描述）。若來源指標與長度皆非 0，尾呼叫 `0x13B4C`（copy_and_send：配置物件、複製 payload、傳送）；否則直接尾呼叫原始傳送器 `0x8A56`，參數相同。

`test.py`：以 `rv.py` 從 `0x13E98` 執行原始指令（`0x8A56`／`0x13B4C` 設為邊界），隨機化 id／channel／來源（含 0）／長度（含 0），與獨立模型比對 20,000 組：分流選擇與傳遞的四個參數皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-13e98-send-dispatch-readable/test.py
```
