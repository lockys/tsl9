# v4.1.60 `0x12C24`：接收中斷處理

`rx_isr.c`（僅離線結構化描述）。接收中斷：

- 讀 sink 週邊 `0x40006400` 的狀態（`+12`）；低兩位元皆為 0（無資料待處理）時直接 `mret`。
- 有資料時以 `0x18D78` 從硬體讀入封包，再以 `register_entry`（`0x12BC8`）登記：handle = `buf[0..1]`、src = `buf+11`、count = `buf[10]`、flag = 0。
- 以 `mret` 結束（中斷返回）。

`test.py`：以 `rv.py` 從 `0x12C24` 執行原始指令（`0x18D78` 在驅動中填入封包資料；`0x12BC8` 為邊界；兩個 `mret` 為終點），與獨立 Python 模型比對 100,000 組、兩路徑（idle／rx）覆蓋：呼叫序列與引數（含萃取出的 handle／count／src）一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；`0x18D78` 硬體讀取本體屬其自身函式。僅離線靜態分析。

```sh
python -I experiments/v4160-12c24-rx-isr-readable/test.py
```
