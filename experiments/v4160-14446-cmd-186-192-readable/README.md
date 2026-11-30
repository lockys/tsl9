# v4.1.60 `0x14446`／`0x1448E`：opcode 186／192 處理器

`cmd_186_192.c`（僅離線結構化描述）。兩個依第一個訊框位元組分流的第二層命令處理器。

- opcode 186：須 `val==1`（否則遠端處理器 `0x14B50`）。再依 `frame[0]`：`1`→遠端 `0x14B3A`；`2`→`svc_control(1,0)`（`0x1264E`）後 `arm_message2(id)`（`0x136D0`）；其他→無動作。
- opcode 192：須 `val==1`（否則遠端 `0x147E4`）。再依 `frame[0]`：`1`→遠端 `0x147C6`；`0`→遠端 `0x147AE`；`2`→`set_slot_flag(id,2)`（`0x13BA6`）後 `selector(0/1/2)`（`0x12AA0`）；其他→無動作。

遠端目標留待後續。

`test.py`：以 `rv.py` 從各處理器入口執行原始指令（四個 provider 與五個遠端目標設為邊界，預置 epilogue 返回位址），隨機化 id／`frame[0]`／值，與獨立模型比對共 40,000 組：兩處理器的值閘與 `frame[0]` 各分支（含呼叫序列）皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-14446-cmd-186-192-readable/test.py
```
