# v4.1.60 `0x16F00`：重試／提交處理器（旗標位元 2／4／1）

`retry_commit.c`（僅離線結構化描述）。依 `flags` 位元（依序檢查 2、4、1，互斥）處理重試／提交：

- bit 2：遞增重試計數 `gp[361]`；超過 2 則歸零，且若 `check(1)==0` 則 `commit(1)`；回傳 `flags^2`。
- bit 4：遞增重試計數 `gp[362]`；超過 2 則歸零，且若 `check(2)==0` 則 `commit(2)`；回傳 `flags^4`。
- bit 1：若 `check(1)` 或 `check(2)` 非 0 則送 `prov88(which, 1, 48)`，否則執行 `0x9AF0()` 與 `effect(0)`；回傳 `flags^1`。
- 皆非：回傳 0。

`check=0x16E88`、`commit=0x16DD4`、`effect=0x12B24`、`prov88`=provider `+88`。

`test.py`：以 `rv.py` 從 `0x16F00` 執行原始指令（五個 provider 設為邊界並回饋受控串流），隨機化 `which`／`flags`／計數／check 回傳，與獨立模型比對 20,000 組：三分支的完整事件序列、計數更新與回傳值皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-16f00-retry-commit-readable/test.py
```
