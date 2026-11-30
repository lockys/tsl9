# v4.1.60 `0x1499A`／`0x149B0`：opcode 193／187 處理器

`cmd_193_187.c`（僅離線結構化描述）。兩個小型第二層命令處理器。

- opcode 193：從 `0x14CC8()` 讀 4 位元組狀態值，以 `copy_and_send(id, 193, &value, 4)`（`0x13B4C`）送出。
- opcode 187：以 `frame[0]` 呼叫 `0x155D0`（副作用），再以 `send_byte(id, 187, 1)`（`0x13F66`）回覆常數 1。

`test.py`：以 `rv.py` 從各入口執行原始指令（`0x14CC8`／`0x13B4C`／`0x155D0`／`0x13F66` 設為邊界，預置 epilogue 返回位址），隨機化 id／狀態回傳／`frame[0]`，與獨立模型比對共 40,000 組：193 的狀態值複製傳送（含 4 位元組內容）、187 的副作用呼叫與回覆位元組皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-1499a-cmd-193-187-readable/test.py
```
