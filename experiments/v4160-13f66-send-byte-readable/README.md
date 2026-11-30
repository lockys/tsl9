# v4.1.60 `0x13F66`／`0x13F7E`：單位元組傳送輔助

`send_byte.c`（僅離線結構化描述）。

- `0x13F66` `send_byte(id, channel, val)`：把單一位元組 `val` 放到堆疊，交給 `copy_and_send`（`0x13B4C`）以長度 1 傳送。
- `0x13F7E` `send_byte_189(id, val)`：以固定通道 189 尾呼叫 `0x13F66`。

`test.py`：以 `rv.py` 分別從 `0x13F66` 與 `0x13F7E` 執行原始指令（`0x13B4C` 設為邊界），隨機化 id／channel／位元組值，與獨立模型比對 20,000 組：兩入口傳給 `copy_and_send` 的 id、channel、長度 1 與該位元組內容皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-13f66-send-byte-readable/test.py
```
