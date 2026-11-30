# v4.1.60 `0x168DE`：I/O 區塊寫入

`io_write_block.c`（僅離線結構化描述，中性 I/O 區塊寫入）。透過位元組原語 `0x16896` 寫一個區塊到 I/O 裝置：依 `which` 低兩位元寫 MMIO `0x40010814`（bit0→16、bit1→1），傳輸命令 `2` 與 `param`，再逐一傳輸 `buf` 的 `len` 個位元組，最後寫 17 至 MMIO `0x40010810`。

`test.py`：以 `rv.py` 從 `0x168DE` 執行原始指令（`0x16896` 設為邊界），隨機化 `which`／`param`／緩衝內容與長度（0..19），與獨立模型比對 20,000 組：`io(2)`、`io(param)`、逐位元組傳輸的完整序列與兩個 MMIO 寫入皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析，未接觸硬體。

```sh
python -I experiments/v4160-168de-io-write-block-readable/test.py
```
