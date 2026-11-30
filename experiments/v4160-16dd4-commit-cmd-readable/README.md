# v4.1.60 `0x16DD4`：提交命令建構

`commit_cmd.c`（僅離線結構化描述）。建構 8 位元組命令緩衝，首字為依 `which` 選定的常數（`1`→`0x14500399`、`2`→`0x39B00370`、其他→0），次字為 0，並以 `0x16CC4(which, buf, 8, 1)` 送出。為 `0x16F00` 重試／提交處理器所呼叫的提交步驟。

`test.py`：以 `rv.py` 從 `0x16DD4` 執行原始指令（`0x16CC4` 設為邊界），窮舉 `which` 0..7 並加隨機值，與獨立模型比對：呼叫參數（`which`、長度 8、`a3=1`）與緩衝兩字內容皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-16dd4-commit-cmd-readable/test.py
```
