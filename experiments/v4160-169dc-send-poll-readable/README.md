# v4.1.60 `0x169DC`：送命令並輪詢狀態（含逾時）

`send_poll.c`（僅離線結構化描述）。以 `io_cmd5`（`0x1693E`）送命令 `(which, 15, 224, want)`，接著以 `0x16994(which, 14) & 224` 讀取裝置狀態輪詢，直到等於 `want`，約 5 tick（`0x81B0`）後放棄。相符回傳 0、逾時回傳 1。被 `0x16E88`／`0x16CC4` 等呼叫。

`test.py`：以 `rv.py` 從 `0x169DC` 執行原始指令（`0x1693E`／`0x81B0`／`0x16994` 設為邊界並回饋受控串流），隨機化 `which`／`want` 與計時／讀取串流（涵蓋相符與逾時），與獨立模型比對 20,000 組：命令送出、輪詢迴圈的完整事件序列與回傳值皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-169dc-send-poll-readable/test.py
```
