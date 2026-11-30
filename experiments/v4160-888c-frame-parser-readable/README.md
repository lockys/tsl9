# v4.1.60 `0x888C..0x8A56`：位元組串流 frame 解析器

`frame_parser.c` 還原這段約 460 bytes 的函式（入口 `0x888C`）。

**前置守門**（`0x888C..0x88E4`）：descriptor 的 `flags` bit5 設定 → 回傳 8；`type != 2` → 0；id 為 `0x2902` → 以 `a5=1` 尾呼叫 `*(0x40144)` provider；id、值需分別等於 `*(GP+36)`、`GP+42` 的 u16，否則回傳 0。

**解析**（`0x88E4..0x8A52`）：先呼叫 `0x81B0` 取 tick，與 `GP+160` 差超過 299 就丟棄半成品（state=0），再逐 byte 餵 7 狀態機：`0x55`、`0x7F`、`cmd`、`len_hi`、`len_lo`、payload（≤1040，緩衝區 `0x2000B9D8`）、checksum（cmd＋長度兩 byte＋payload 的 8-bit 和）。checksum 相符就呼叫 `0x14056(ctx, cmd, payload, len)`；每個 frame 結束或錯誤後 state 歸 0。

`test.py`（`rv.py` 直譯器）在 tick、deliver、provider 邊界停下，3,000 組隨機初始狀態（0..7）與位元組流（合法 frame、壞 checksum、被破壞的 frame、雜訊、長度 0／1040／1041）：回傳值、deliver 事件（cmd、payload、長度）、全部狀態欄位（`GP+138/142/156/160/164/165`）與 1040-byte 緩衝區都與 Python 對應模型一致；287 個送達 frame、474 次轉送、597 次忙碌。結果見 `verification.json`。

限制：C 把 GP 欄位抽成 struct、descriptor 抽成純量參數，C 本身已通過 clang riscv32 的 C11／C++17 編譯，但沒有與原始位元碼比對；欄位名稱（cmd、sum 等）為推測；callee 語意未證實。僅離線靜態分析。

```sh
python -I experiments/v4160-888c-frame-parser-readable/test.py
python -I experiments/compile_check_readable.py
```
