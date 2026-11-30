# v4.1.60 `0x1693E`：I/O 固定命令序列（命令 5）

`io_cmd5.c`（僅離線結構化描述，中性 I/O 序列）。依 `which` 低兩位元寫 MMIO `0x40010814`，透過位元組原語 `0x16896` 傳輸命令 `5` 與三個參數 `p1`／`p2`／`p3`，再寫 17 至 `0x40010810`。屬此 I/O 周邊存取族。

`test.py`：以 `rv.py` 從 `0x1693E` 執行原始指令（`0x16896` 設為邊界），隨機化 `which` 與三參數，與獨立模型比對 20,000 組：四值傳輸序列與兩個 MMIO 寫入皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析，未接觸硬體。

```sh
python -I experiments/v4160-1693e-io-cmd5-readable/test.py
```
