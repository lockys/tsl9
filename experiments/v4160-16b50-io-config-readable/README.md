# v4.1.60 `0x16B50`：I/O 配置寫入

`io_config.c`（僅離線結構化描述）。建構小型區域緩衝 `{0x20, 0x24, _, _, 0xFF, 0xE0, 0x00, 0x00}`（偏移 0 的半字 `0x2420`、偏移 4 的字 `0x0000E0FF`），再以 `io_write_block`（`0x168DE`）送出選擇位元組 `buf[idx]` 與偏移 4 的 4 位元組 payload `{0xFF,0xE0,0x00,0x00}`。實務上以 `idx=0`（選擇 `0x20`）與 `idx=1`（選擇 `0x24`）呼叫。被 `0x16E88` 配置序列呼叫。

`test.py`：以 `rv.py` 從 `0x16B50` 執行原始指令（`0x168DE` 設為邊界，將緩衝所在堆疊區清零使間隙位元組確定為 0），隨機化 `which`／`idx`（0..7），與獨立模型比對 20,000 組：選擇位元組、長度 4、payload 內容皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-16b50-io-config-readable/test.py
```
