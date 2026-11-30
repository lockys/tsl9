# v4.1.60 `0xA204..0xA38E`：指示樣式狀態機

`indicator.c`（僅離線結構化描述）：以 GP 位元組（`172` 輸出旗標、`174` 待處理、`175` armed、`176` 索引、`178` phase、`179` hold、`180` mode）加上設定區塊 `cfg[3]/[4]/[9]` 維護一個小狀態機，輸出樣式代碼 `1/3/9/10/11/12` 給 `0xB6EA`。

- `0xA204 indicator_step(trigger)`：輸出旗標設定時改走 `0xD05C(3,1,0)`（需 `0x8202`）；無 trigger 時 hold 計數遞減，歸零時翻轉 phase；有 trigger 且 hold 為 0 時載入 hold，依 `cfg[4]>>6`（0／1／2＝翻轉／3）設定 mode、依 `cfg[9]&3`（0／1／2＝保持／3＝呼叫 `*(0x40038)`）設定 phase；mode 非 0 時代碼＝（mode==3 ? 10:12）或（11:9）依 phase，mode 為 0 且無待處理時代碼 3／1。
- `0xA2EA`＝`step(1)`。
- `0xA2EE indicator_event(v)`：`0x829E != 1` 則轉送 `0x10816(v)`；否則依 `0x81DE` 位元 0 呼叫 `step(v)`，位元 1 且 `0x821E(2)` 成立、`v≠0`、`cfg[3]&15≠15` 時索引＋1、armed、`timer_start(0x9F74, 0, v*1000, 0)`。
- `0xA37C`：清零 5 bytes（`GP+172`）。

`test.py`（`rv.py`；`0x8202／829E／81DE／821E` 真實執行，6 個 callee 為邊界 stub）20,000 組隨機設定／GP 狀態／觸發值：事件序列與引數、GP 狀態位元組最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；樣式代碼與欄位的實體意義未由 BIN 證實。`0xA38E` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-a204-indicator-readable/test.py
```
