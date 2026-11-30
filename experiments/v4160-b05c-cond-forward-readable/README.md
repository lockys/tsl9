# v4.1.60 `0xB05C`：條件式轉送

`cond_forward.c`（僅離線結構化描述）。查詢 `0x1069E(arg)`，若結果非 0 則呼叫 `0x820C(2)` 並尾呼叫 `0xAE0E(arg)`；否則直接返回。填補 `0xB05C..0xB080` 的程式碼空隙。

`test.py`：以 `rv.py` 從 `0xB05C` 執行原始指令（三個 provider 設為邊界，預置 epilogue 返回位址），隨機化 `arg` 與查詢回傳，與獨立模型比對 20,000 組：零回傳返回、非零回傳走 `0x820C(2)`＋`0xAE0E(arg)` 皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-b05c-cond-forward-readable/test.py
```
