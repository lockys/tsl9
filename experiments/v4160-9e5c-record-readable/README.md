# v4.1.60 `0x9E5C..0xA054`：持久 8-byte 記錄、看門狗設定與旗標／計時器小函式

`record.c`（僅離線結構化描述）：

- **記錄**（flash `0x08077B00` 起 8 bytes；`byte1=16` 格式、`byte2..3` 標籤 u16、`byte4` 狀態）：
  - `0x9E5C` 寫入：把 8 bytes 複製到 256-byte 堆疊緩衝，再以 `flash_write256`（`0x9C0A`）整塊寫入。**注意：緩衝只初始化前 8 bytes，其餘 248 bytes 寫入的是堆疊內容**（原始行為，照實呈現）。
  - `0x9E84` 讀取（回傳兩個 word）。
  - `0x9EA6` `record_set_status(v)`：最多 5 次「讀取→相符即回傳 0→改寫 `byte4`」，仍不符回傳 1；`0x9EE0` 以 `v=1` 呼叫後 `park(0)`（`0x99E8`）。
  - `0x9EF0` `record_set_tag(tag)`：寫入 `byte2..3` 後呼叫 `0x937E` 重算 `GP+167`。
  - `0x9F12` `record_normalise`：`GP+169=0`；`byte1≠16` 或 `byte4≠0` 時改為 16／0 並寫回，最後 `0x937E`。
- `0x9F4C`：獨立看門狗風格序列（`0x40003000`：`0x5555`、`3`、`1500`、`0xAAAA`、`0xCCCC`）。
- 旗標／計時器小函式（`GP+172` 輸出旗標、`173` 保持計數、`174` 待處理）：`0x9F74`、`0x9F7A`（`cfg[8]&16` 時 ＝ `0x8202() ? GP+354^1 : 0`）、`0x9FB2`（待處理時清除並尾跳 `0x17320`）、`0x9FC2`、`0x9FC8`（條件成立時 `timer_start(0x9F7A, 0, 10000, 0)`）、`0xA00C`、`0xA024`、`0xA02E`（`timer_start(0x9FB2, 0, 5000, 0)`）、`0xA04A`。

`test.py`（`rv.py` 直譯器；`0x8202` 真實執行，其餘 10 個 callee 以邊界 stub 模擬）6,000 組隨機記錄／旗標／設定／編程失敗，涵蓋 16 種函式：事件序列與引數、回傳值、記錄前 8 bytes、`GP` 旗標視窗與看門狗暫存器的最終內容皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位用途為推測，僅描述運算，不含繞過或偽造。`0xA054` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-9e5c-record-readable/test.py
```
