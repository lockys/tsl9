# v4.1.60 `0x140EC`／`0x1417A`：主派發器的 opcode 174／173 處理器

`cmd_173_174.c`（僅離線結構化描述）。主命令派發器（`0x14056`）中 opcode 174 與 173 的處理器。兩者都先以 `0x92F2(ptr, val & 0xFF)` 驗證 payload；回傳非 0 則丟棄命令。否則都以 `0x90B0` 註冊後續回呼 `0x13F88`，並在 `0x81AA()` 回報忙碌時以 `0x9EF0(0)` 釋放。最後動作不同：

- opcode 174：若忙碌另呼叫 `0xE20C()`；再以 `send_byte(id, 174, 1)`（`0x13F66`）回應。
- opcode 173：執行 `reset_handler(id, 173)`（`0x1400C`）。

`test.py`：以 `rv.py` 從 `0x14056` 以 opcode 173／174 執行原始指令（七個 provider 設為邊界），隨機化 id／ptr／val 與驗證／忙碌回傳，與獨立模型比對 20,000 組：驗證拒絕、註冊 `0x13F88`、忙碌分支、結尾動作（送位元組／重設）皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-140ec-cmd-173-174-readable/test.py
```
