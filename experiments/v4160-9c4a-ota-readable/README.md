# v4.1.60 `0x9B4E..0x9E5C`：裝置自身的韌體更新（OTA）命令處理

`ota_cmd.c` 以結構化方式還原本裝置 BLE 服務的更新命令處理（僅離線靜態描述，不含任何繞過或偽造）：

- `0x9B4E` `led_init`：`GP+168=0`；`cfg[3]&16` 時 `timer_start(0x9AD2, 0, 5000, 0)`；`gpio_setup(0x40010800, 2, 16)`；尾呼叫 `0x9AF0`。
- `0x9C0A` `flash_write256(addr, src)`：關中斷、`0x18E98`（解鎖）、`0x18E90(49)`、`0x18EC4(addr)`（抹除）、`0x18EF2(addr, src)`（編程）、`0x18EB6`（上鎖）、開中斷。
- `0x9B8E` `page_send(ch, cmd, page)`：配置 1026 bytes，前兩 byte 為大端頁號，後接 1024 bytes 頁資料，經 `0x8A56` 送出後釋放。
- `0x9C4A` 命令分派（ASCII 命令碼）：
  - `'S'`(83) 開啟 session：`uid_mismatch(d+1, len−1)==0` 且 `d[0]==0` 才設 `GP+169=1`，否則清 0；回覆 `{狀態, 1}`（失敗狀態 `0xFF`）。
  - `'R'`(82) 讀頁：需 session、長度 16、識別碼相符；頁 = `d[0..1]` → `page_send`。
  - `'W'`(87) 寫頁：需 session、長度 1026；頁位址 `(0x20004+page)<<10`，需 `位址−0x08001000 ≤ 0x6F00`；資料先對齊到 4 bytes 邊界（必要時 `copy` 往前移），以 4 個 256-byte 區塊抹除並編程，逐字回讀比對，失敗回覆 `255`，成功則 `page_send` 回傳該頁。
  - `'U'`(85) 結束：清 session；識別碼相符時（`d[0]==1` 另排程 `0x8E18`＠200 與 `0x9EE0`＠400）回覆 1。
  - `'E'`(69)：需 session、長度 15、`d[0]==0`、識別碼相符：清 session、排程 `0x8E18`＠200 與停機 `0x99E8`＠400、回覆空資料。

`test.py`（`rv.py` 增補 `csrc`；16 個邊界以測試端 stub 模擬：配置、複製、識別碼比對、flash 編程、傳送等）6,000 組隨機命令／長度／資料對齊（0..4）／session／識別碼比對結果／編程失敗：事件序列與引數、session 旗標、2 KB flash 視窗最終內容皆與 Python 對應模型一致；覆蓋 `S/U/W/R/E`、未知命令與 `led_init`（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；`0x9EE0`（重啟排程）以外的 callee 語意與欄位名稱為推測。識別碼比對的用途（綁定／授權）僅描述其運算。`0x9E5C` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-9c4a-ota-readable/test.py
```
