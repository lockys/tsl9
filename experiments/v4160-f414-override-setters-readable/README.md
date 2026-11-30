# v4.1.60 `0xF414..0xF860`：欄位請求的 setter／getter 與兩個閃爍 tick

`override_setters.c`（僅離線結構化描述）。這些函式寫入 RAM `0x2000BF90` 的請求區塊，由前一批的 `apply_overrides`（`0xF1C2`）套用到 frame；全域 frame 位於 RAM `0x2000C1D0`。

- `0xF414`／`0xF468`：把 `frame[3]` bit3 保持 5000 ticks 後解除。
- `0xF4D0` `blink_a_tick`：50 ticks 半週期，以 phase 驅動 frame(1,2) 的 `frame[3]` bit3、`frame[5]` bit7。
- `0xF578` `blink_b_tick`：開／關／開／關各 135 ticks，再停 1500 ticks。
- `0xF47E` `blink_switch`：兩個輸出共用一個 tick 的共通開關；只有另一個輸出閒置時才啟動／取消 tick。四個包裝：`0xF688`、`0xF6BA`（blink A）、`0xF6EC`、`0xF71E`（blink B）。
- `0xF750`／`0xF796`：常亮的 `frame[5]` bit7／`frame[3]` bit3。
- `0xF630`／`0xF63C`：strip 模式（後者 10000 ticks 後由 `0xF0C6` 結束）。
- 其餘為單位元組 setter／getter（`0xF65C`、`0xF666`、`0xF672`、`0xF67E`、`0xF6B0`、`0xF6E2`、`0xF714`、`0xF746`、`0xF78C`、`0xF7D2`、`0xF7DC`、`0xF7EC`、`0xF800`、`0xF80A`、`0xF818`、`0xF822`、`0xF82C`、`0xF838`、`0xF84A`）。

這批也確認了上一批結構中 +17（blink A phase）與 +22（blink B step）兩個欄位，已同步更名。

`test.py`：以 `rv.py` 執行原始指令（`0xF1C2`、timer、`0x82A8`、`0x9792`、`0x13D48`、fill 為邊界 stub；`blink_switch` 內的 tick 呼叫以邊界記錄），與獨立 Python 模型比對 150,000 組、31 個入口全部覆蓋：事件序列與引數、傳給 `0xF1C2` 的 frame 內容、回傳值、24 位元組區塊最終值皆一致（`verification.json`）。`rv.py` 新增 `not`。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位依位元位置命名，實際意義未定。僅離線靜態分析。

```sh
python -I experiments/v4160-f414-override-setters-readable/test.py
```
