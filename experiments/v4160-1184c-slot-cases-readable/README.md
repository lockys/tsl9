# v4.1.60 `0x1184C` / `0x11948`：frame 類型 5／6 的 slot 處理

`slot_cases.c`（僅離線結構化描述；欄位依位移命名）。兩者皆為 `0x11544` 分派器的 case，操作 RAM `0x2000BFEC` 的 3×12 slot 表。

- `0x1184C` `slot_case5`：先 `+92(hb,16)`。
  - `frame[1]==0`：以 `0x10D9A` 找空槽。無空槽 → `+380(frame[10..11])`。有空槽 → 設 `slot.handle=frame[10..11]`、`+76(slot+4, frame+4, 6)`、（目前記錄存在時 `cur[32]=handle`）、`0x110F8`（彙整建立）；再視目前記錄：存在 → `+88(hb,16,0x1F40)`、`+232(handle,1,0xFFFF,hb)`；不存在 → `slot.counter=0`、`0x10EB2(free,1)`。
  - `frame[1]!=0` 且目前記錄存在：`0x10D60`、`0x10E82(2)`、`timer_start(0x9508,0,100,0)`。
  - 所有路徑收尾：清 `0x2000BFE0`、`0x10DCC`（掃描）。
- `0x11948` `slot_case6`：以 `frame[4..5]` 配對 slot handle（無相符即返回）；把該 slot 標為 `0xFFFE0080`（handle 變回空位標記 `0xFFFE`）、`slot.counter=0`、`+72(slot+4,0,6)`；目前記錄存在 → `0x10D60`、`0x10E82(2)`，否則 → `0x110F8`；最後 `0x10DCC`。

`test.py`：載入真實 ROM 跳躍表後，以 `rv.py` 從 `0x11544`（type 5／6）執行原始指令（提供者與輔助函式為邊界，`0x10D9A` 與 slot 讀寫以原始指令執行），與獨立 Python 模型比對 150,000 組、八條路徑全部覆蓋：呼叫序列與引數、slot 表 36 位元組與 `cur[32]`／`0x2000BFE0` 最終值皆一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；提供者各槽與欄位語意為依角色推測。僅離線靜態分析。

```sh
python -I experiments/v4160-1184c-slot-cases-readable/test.py
```
