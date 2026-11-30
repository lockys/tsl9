# v4.1.60 `0xFF56..0x10288`：frame 變體偵測、數值解碼與暫時動作

`misc_frames.c`（僅離線結構化描述）：

- `0xFF56` `variant_detect`：連續累計 5 個「`frame[3]` 等於 `0xED00(frame,0)` 且 `frame[4]<=15`」的 frame 後設定 `GP+354`（此旗標在 `input_dispatch` phase 2 等處被讀取）。
- `0xFFA4` `variant_request_send`：變體成立且有待送請求（`GP+300` 種類、`GP+301` 次數）時，計數加 1、設定請求位元、重算 `frame[3]` 後送出。`0x10022` 設定請求（重複時 10 次），`0x10032` 清除。
- RAM `0x2000BFA8` 數值區塊：`0x10044` 32 位元值除以 100（全 1 視為無效）、`0x10096` 14 位元有號值、`0x100D6` 單一位元、`0x10100` 兩個 11 位元有號值；值改變時呼叫 `0x13C4E`。getter：`0x1008A`、`0x100C8`、`0x100F6`、`0x10130`（`GP+357` 為 7／8 時回 0）；`0x10158` 清除。
- `0x101DE` `moment_start(which)`：依 cfg 位元開啟四種功能之一（`0xBD6E`、`0xCC8C`、`0xF688`、`0xF6BA`）並記錄於 `GP+304..307`；`0x1016E` `moment_restore` 在 `0xB6A8()` 仍為真時每 100 ticks 輪詢，之後把開啟的功能關閉。`0x10276` 清除。

`test.py`：以 `rv.py` 執行原始指令（callee 為邊界 stub），與獨立 Python 模型比對 200,000 組、16 個入口全部覆蓋：事件序列與引數、送出的 frame、回傳值（含符號延伸）、各狀態位元組／數值區塊／frame 最終值皆一致（`verification.json`）。`rv.py` 新增 `lh`。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；數值的物理意義未命名；`0x10100`／`0x10130` 的索引只測 0..1。僅離線靜態分析。

```sh
python -I experiments/v4160-ff56-misc-frames-readable/test.py
```
