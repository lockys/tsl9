# v4.1.60 `0x144D2`／`0x144F8`：opcode 240／176 處理器

`cmd_240_176.c`（僅離線結構化描述）。兩個第二層命令處理器。

- opcode 240：須 `val > 13`。以 `0x92F2(frame, 14)` 驗證；有效則把尾端 payload 轉送至事件派發器 `0x126A0(id, frame+14, (val-14)&0xFFFF)`；否則無動作。
- opcode 176：若 `frame[0]==1`，`set_slot_flag(id,1)`（`0x13BA6`）後執行限流刷新 `0x13C4E`；否則導向遠端處理器 `0x14740`。

此二者把先前還原的事件派發（`0x126A0`）、限流刷新（`0x13C4E`）接進命令處理。

`test.py`：以 `rv.py` 從各入口執行原始指令（四個 provider 與遠端目標設為邊界，預置 epilogue 返回位址），隨機化 id／`frame[0]`／值／驗證回傳，與獨立模型比對共 40,000 組：240 的長度閘、驗證與轉送參數，176 的 `frame[0]` 分流皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-144d2-cmd-240-176-readable/test.py
```
