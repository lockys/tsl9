# v4.1.60 `0x126A0`：連線事件分派

`evt_dispatch.c`（僅離線結構化描述）。依 `packet[0]` 分派的連線事件處理：

- 先 `*0x2000BFDA = handle`。
- `packet[0]-1` 大於 6 → 無動作返回。
- 否則經 ROM `0x1A58C` 的 7 項跳躍表路由到五個 inline 處理本體之一（子類型 0／1／3／4／6）；子類型 2／5 無動作。

各 case 本體各自做清理、旗標更新與尾呼叫（如 case 0 做 `0x10D60`＋兩個旗標＋尾呼叫 `0x10DCC`、case 3 尾呼叫 `0x110F8`），屬各自批次。

`test.py`：載入真實 ROM 跳躍表後，以 `rv.py` 從 `0x126A0` 執行原始指令（五個 case 入口為終點標記），與獨立 Python 模型比對 120,000 組、全部子類型（含 >6）覆蓋：路由去向與 `0x2000BFDA` 的 handle 一致（`verification.json`）。

備註：初稿誤把數個 case 當成單純 return，實際上它們以 4 位元組 `j` 尾呼叫後續處理（linear.asm 顯示 case 3 為 `j 0x110F8`）；已改為把各 case 入口當終點標記，正確驗證路由。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；各 case 本體屬後續批次。僅離線靜態分析。

```sh
python -I experiments/v4160-126a0-evt-dispatch-readable/test.py
```
