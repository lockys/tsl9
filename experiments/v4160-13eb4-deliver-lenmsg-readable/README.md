# v4.1.60 `0x13EB4`：長度前綴訊息投遞回呼

`deliver_lenmsg.c`（僅離線結構化描述）。`0x13CDC` 所排程的投遞回呼。給定長度前綴訊息物件（`obj[0]`=長度、`obj[1..]`=payload），對 `0x2000C794` 表格每個 `id!=0xFFFE`、旗標（`+5`）`==0`、active（`+4`）非 0 的槽，以 `send_dispatch`（`0x13E98`）在通道 186 送出，再以 provider `+104` 完成物件。物件為 null 則立即返回。

`test.py`：以 `rv.py` 從 `0x13EB4` 執行原始指令（`0x13E98`／`+104` 設為邊界），隨機化表格、物件內容並涵蓋 null，與獨立模型比對 20,000 組：每個合格槽的 `send_dispatch(id, 186, obj+1, obj[0])` 參數、完成尾呼叫與回傳值皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-13eb4-deliver-lenmsg-readable/test.py
```
