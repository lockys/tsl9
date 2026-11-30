# v4.1.60 `0xEBAC..0xEE30`：按壓追蹤狀態機與小型旗標處理

`press_tracker.c`（僅離線結構化描述）：

- `0xEBAC` `press_track(cur, none, state)`：8 位元組狀態（state、count、id、since）。把「目前作用中的 id」轉成 `input_dispatch`（`0xE220`）的五個 phase：
  - phase 0：啟動（同一 id 連續啟動時 count 累加；id 58..61 一律接受；中途換成別的 id 則 count 設 255 表示序列作廢）。
  - phase 1：未滿 500 ticks 就換掉／放開。
  - phase 2：放開後超過 499 ticks，回報累計 count（序列作廢時不回報）。
  - phase 3：同一 id 持續超過 499 ticks（長按）。
  - phase 4：長按後放開。
- `0xECA8` `store_and_report`：值只接受 `va`／`vb`；`0x828C()` 為真且值有變時發出對應事件碼並回傳該結果，否則回傳 0。
- `0xED00` `frame_sum_skip`：`frame[0]+frame[1]` 加上 `frame[2]` 個 payload 位元組的 8 位元和，可略過一個索引。
- `0xED36`：`cfg[8]` bit6 開啟時，`GP+264` 的 0↔1 轉換會呼叫 `0xBD5A`，並把旗標寫入 frame(1,9) 第 3 位元組 bit2 後送出（長度位元組非 0 時）。
- `0xEDA6`：`cfg[8]` bit5 開啟時，`GP+266` 變化連動 `0xCC78`，以 `GP+265` 記錄是否由本函式開啟。
- `0xEDF2`：切換 RAM `0x2000BF8C` 並以同一 frame 位元送出。

`test.py`：以 `rv.py` 執行原始指令（callee 為邊界 stub，`0x82A8` stub 會填入隨機 frame），與獨立 Python 模型比對 200,000 組：呼叫序列與引數、送出的 frame 內容、回傳值、狀態結構與各旗標最終值皆一致；五個 dispatch phase 都有覆蓋（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-ebac-press-tracker-readable/test.py
```
