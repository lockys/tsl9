# v4.1.60 `0x16858`：收尾派發

`finish_dispatch.c`（僅離線結構化描述）。建構小型區域緩衝 `{0x00020000, 0x0004}`=位元組 `{0,0,2,0,4,0}`，讀偏移 `idx*2` 的半字（idx 0/1/2 → 0/2/4），依 `sel` 尾呼叫 provider：`sel!=0` → provider `+556`（`gp[363], hw, 1600`），否則 provider `+92`（`gp[363], hw`）。被 `0x16CC4` 提交配置收尾呼叫。

`test.py`：以 `rv.py` 從 `0x16858` 執行原始指令（provider `+556`／`+92` 設為邊界），隨機化 `idx`（0..2）／`sel`／`gp[363]`，與獨立模型比對 20,000 組：半字值與尾呼叫參數皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-16858-finish-dispatch-readable/test.py
```
