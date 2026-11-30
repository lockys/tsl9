# v4.1.60 `0x171BA`：縮放感測讀值

`scaled_read.c`（僅離線結構化描述）。透過 provider 槽 `+96`（引數 `gp[365]` 與 `1`）讀取原始感測值，縮放 10/16 並加 50，回傳轉換後的值（用於狀態記錄的 16 位元欄位，即 `0x13346` 狀態建構器的 `B[20..21]`）。

`test.py`：以 `rv.py` 從 `0x171BA` 執行原始指令（provider `+96` 設為邊界並回饋受控值），隨機化 `gp[365]` 與原始讀值，與獨立模型比對 20,000 組：讀取引數 `(gp[365],1)` 與公式 `(raw*10>>4)+50` 皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-171ba-scaled-read-readable/test.py
```
