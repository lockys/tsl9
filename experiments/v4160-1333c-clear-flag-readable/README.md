# v4.1.60 `0x1333C`：清除預設旗標位元組

`clear_flag.c`（僅離線結構化描述）。把單一旗標位元組 RAM `0x2000C794` 清零後返回。此位址緊接在槽 E（`0x2000C694`）256 位元組預設區塊之後，是預設組的一個獨立旗標。

`test.py`：以 `rv.py` 從 `0x1333C` 執行原始指令，隨機化旗標與相鄰位元組，比對 20,000 組：`0x2000C794` 歸零且相鄰位元組不受影響（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-1333c-clear-flag-readable/test.py
```
