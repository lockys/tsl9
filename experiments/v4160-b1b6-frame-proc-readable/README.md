# v4.1.60 `0xB1B6`：設定閘控的訊框處理器

`frame_proc_b1b6.c`（僅離線結構化描述）。以設定位元組 `gp[198]` 閘控的訊框處理器（型別 659 等尾跳至此）。若該位元組 bit 7 為 0 則不動作；否則清除 bit 7，並以低 7 位 `v` 編修 `frame[3]`：

- `v <= 1`：`frame[3] = (frame[3] & 0xE3) | ((v & 7) << 2)`。
- `v == 2`：`frame[3] = (frame[3] & 0xE3) | 0x18`。
- `v  > 2`：`frame[3]` 不變。

接著 `frame[9] += 16`、`frame[10] = 0xED00(frame, 7) & 0xFF`，並以 `frame_send`（`0x12A08`）送出訊框。

`test.py`：以 `rv.py` 從 `0xB1B6` 執行原始指令（`0xED00`／`0x12A08` 設為邊界，預置 epilogue 返回位址），隨機化訊框／設定位元組／`0xED00` 回傳，與獨立模型比對 20,000 組：閘控、三種 `v` 分支的 `frame[3]` 編修、`frame[9]`／`frame[10]` 更新、以及送出呼叫皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-b1b6-frame-proc-readable/test.py
```
