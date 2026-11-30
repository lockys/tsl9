# v4.1.60 `0xEE30..0xF0D0`：輸出位元的開／關序列器

`blink_seq.c`（僅離線結構化描述）。RAM `0x2000BF84` 的 12 位元組區塊（index、count、table 指標、level、fast、remaining）由兩種驅動共用，輸出位元經 `0xEDF2`（前一批的 `flag_bf8c_toggle`）以 frame(1,9) 送出：

- 表格播放器：`0xEF76` `bs_play(which)` 選 ROM 間隔表 `0x1A430`／`0x1A454`／`0x1A478`（17／17／53 個 ticks 間隔，開、關交替），20 ticks 後開始；`0xEE30` `bs_step` 為 timer callback，每步切換輸出並排下一個間隔；`0xEE9A` `bs_stop` 停止並把輸出歸 0。播放中再呼叫 `bs_play` 只會停止。
- 脈衝計數器：`0xF016` `bs_pulses(pulses, fast)`；`0xEEE0` `bs_pulse` 每個脈衝寬 50（fast 時 11）ticks，週期 200（fast 時 100）ticks，最後一個脈衝結束時清除 busy 位元組。
- `0xF058` `bs_free_run(on)`：以 `cfg[3]` 最高兩位元選 25／32／40 ticks 的重複切換；關閉時取消 timer 並把輸出歸 0。
- `0xEF6C` 讀 level；`0xF0B0` 清除整個區塊；`0xF0C6` 清除 RAM `0x2000BF96`。

`test.py`：以 `rv.py` 執行原始指令（`0xEDF2`、`0xBD50`、`0xBD46`、timer 啟動／取消、fill 為邊界 stub；`0xEE9A` 在 `bs_play`／`bs_pulses` 內以原始指令執行），與獨立 Python 模型比對 120,000 組：事件序列與引數、回傳值、12 位元組區塊與兩個狀態位元組最終值皆一致；並確認 C 檔三張間隔表與 ROM 位元組相同（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；輸出位元對應的實體裝置未命名。僅離線靜態分析。

```sh
python -I experiments/v4160-ee30-blink-seq-readable/test.py
```
