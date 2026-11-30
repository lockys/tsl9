# v4.1.60 opcode 161／166／167／162／164 處理器

`cmd_misc_ops.c`（僅離線結構化描述）。五個小型第二層命令處理器：

- `161`（`0x149C2`）：`0x17344((frame[0]!=0)?1:0, 1)`。
- `166`（`0x149D4`）：`frame[0]!=0` → `0xA664()`，否則 `0xA6AA()`。
- `167`（`0x149EA`）：`0x163AC(id, 167, frame[0])`。
- `162`（`0x149FC`）：若 `frame[0]∈[1,5]` 呼叫 `0xB6F4(frame[0])`；一律回覆 `send_byte(id, 162, frame[0])`。
- `164`（`0x14A40`）：若 `0x92F2(frame, val&0xFF)==0` 執行 `reset_handler(id, 164)`（`0x1400C`）。

`test.py`：以 `rv.py` 從各入口執行原始指令（八個 provider 設為邊界，預置 epilogue 返回位址），隨機化 id／`frame[0]`／值／驗證回傳，與獨立模型比對共 100,000 組：五處理器的分支與呼叫參數皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-149c2-cmd-161-166-167-162-164-readable/test.py
```
