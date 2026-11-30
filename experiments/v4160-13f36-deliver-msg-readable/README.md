# v4.1.60 `0x13F36`：12 位元組訊息投遞回呼

`deliver_msg.c`（僅離線結構化描述）。`0x13660`／`0x136D0`／`0x13740` 這些 12 位元組訊息建構器所排程的投遞回呼。拆解訊息標頭並交給 `send_dispatch`（`0x13E98`）：id=`msg[0]`（u16）、channel=`msg[2]`（型別位元組）、src=`msg[4]`（payload 字）、len=`msg[8]`（u16，即建構時的 256 常數），再以 provider `+104` 完成物件。物件為 null 則立即返回。

`test.py`：以 `rv.py` 從 `0x13F36` 執行原始指令（`0x13E98`／`+104` 設為邊界），隨機化訊息內容並涵蓋 null，與獨立模型比對 20,000 組：`send_dispatch` 的四個欄位、完成尾呼叫與回傳值皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-13f36-deliver-msg-readable/test.py
```
