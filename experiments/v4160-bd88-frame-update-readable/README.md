# v4.1.60 `0xBD88..0xC35A`：frame 逐筆更新處理

`frame_update.c`（僅離線結構化描述）：以 `msg[3]&3` 分流，其餘返回。為忠實呈現含三張跳躍表（`0x19E08`、`0x19E50`、`0x19E7C` 起）的原始流程，C 以 `goto` 標籤保留原始位址（`bea4`、`bf24`、`c194`、`c27a`、`c308`、`c2b8` 等）。RAM 位元組自 `0x2000BEFC` 起（`R[1]` BEFD、`R[16]` BF0C、`R[17]` BF0D、`R[18]` BF0E、`R[19]` BF0F、`R[20..23]` BF10..BF13、`R[24]` BF14）。

- **k==0**：依 `cfg[10]` 位元（2、8）調整 `msg[9]`／`msg[10]` 欄位；`R[19]` 倒數狀態機（0＝待命、1..5 計數、>5 另一路）驅動 `0xBD6E`、`0x10402()` 比較（`((cfg[10]>>4)&3)*10` 有號比較）、`0xEF6C`、`0xB6A8`、`0xF016` 並改寫 `msg[3]` bit2；收尾 `bea4`：`R[16]==15` 且 kind 為 7／8 時清除、翻轉 `BEFD`、`msg[6]` 高 2 bits 設為 2。
- **k==1**：遞減 `R[17]`／`R[18]` 並改寫 `msg[3]`／`msg[4]` 欄位；`alt` 為真時 `0xC7E8` 結果改寫 `msg[8]`／`msg[9]` 並可能啟動 `timer_start(0xB5F6, 0, 50, 0)`；再依 `R[16]`（1..18）經跳躍表 #1 改寫 `msg[3..6]` 欄位，並依 kind 走 `0xC27A`（表 #3）或 `0xC19C`（表 #2）；最後 `0xA204(0)`。
- 任一路徑有修改（`changed`）時，結束前 `0x12A08(msg)` 送出。

`test.py`（`rv.py`；10 個邊界 stub，三張跳躍表自 BIN 載入）200,000 組隨機 frame／RAM／設定／callee 回傳，涵蓋 `msg[3]&3` 四種值與 kind 7／8 對一般 kind 的八種組合：事件序列與引數（含送出的 12 bytes）、RAM 位元組與 frame 最終內容皆與獨立 Python 模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實，僅描述運算。`0xC35A` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-bd88-frame-update-readable/test.py
```
