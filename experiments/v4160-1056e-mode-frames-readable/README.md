# v4.1.60 `0x1056E..0x109C4`：frame 判別式、mode 選擇與相關輔助

`mode_frames.c`（僅離線結構化描述）：

- 判別式：`0x1056E`、`0x1059C`、`0x105C4`、`0x105D0`、`0x105EC`（依 frame 位元組內容回傳 0／1）；`0x1069E` 檢查 `frame[10]` 是否等於 `0xED00(frame,7)`。
- mode：`0x1074C` `mode_set(mode)` 依序呼叫 `0xD272`、`0xB0FC`、`0x820C(0)`、`0x10032`，寫入 RAM `0x2000BFB4/5`，`0x12B24(mode)`；mode 非 0 時啟動 500 ticks 重複 timer（`0x9B36`），mode 6 另啟動 20 ticks 的產生器。`0x107C0` 為 `mode_set(0)`；`0x1070A` 全部重置。
- `0x107C6` `mode_vote`：判別式連續成立達上限次數時選定 mode；`0x1083C` `mode_keepalive`：判別式成立時把 mode 再保留 2000 ticks（`0x10936` 為其包裝）。
- `0x10630` `gen_tick`：依 ROM `0x1A4F4` 兩列表格產生並送出一個 frame（計數 0..15 循環）。
- `0x1061C`／`0x10816`：RAM `0x2000BFB8` 計時旗標的結束／啟動（秒數 × 1000 ticks）。
- `0x106C0`／`0x106E0`／`0x10870`：把 frame 位元轉成 id 83..87（82 表示無）送進 `press_track`（`0xEBAC`），600 ticks 後自動釋放；`cfg[8]` bit7 可停用。
- `0x108D8`／`0x10944`：判別式成立且計時旗標為真時，調整 frame 的幾個欄位後重送（前者用 ROM `0x1A4E4` 表）。
- `0x106E8`：`0x828C()` 為假時遞增 RAM `0x2000BFB4`。

`test.py`：以 `rv.py` 執行原始指令（載入真實 ROM 表；callee 為邊界 stub，判別式與 `0x1083C`、`0x10032`、`0x1061C` 以原始指令執行），與獨立 Python 模型比對 200,000 組、21 個入口全部覆蓋：事件序列與引數、送出的 frame、回傳值、狀態位元組與 frame 最終值皆一致；並確認 C 檔兩張表與 ROM 位元組相同（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；各 mode 與 frame 的實際意義未命名。僅離線靜態分析。

```sh
python -I experiments/v4160-1056e-mode-frames-readable/test.py
```
