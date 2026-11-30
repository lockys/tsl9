# v4.1.60 `0xFB1E..0xFF56`：frame(1,13) 的請求套用與輪詢狀態機（GP+288..GP+299）

`frame13.c`（僅離線結構化描述）：

- `0xFBA2` `f13_apply`：把待處理請求套用到 frame(1,13)：`frame[3]` bits0..1（`GP+290`）、依 `cfg[7]`／`cfg[1]` 的固定調整、`frame[3]` bits2..3 的保持／20 ticks 脈衝（`GP+288`，脈衝結束由 `0xFD3E` 觸發）、`frame[5]` bit6（`GP+289`）。有變更時遞增 `frame[9]` 高半位元組、以 `0xED00(frame,7)` 重算最後一個 payload 位元組後送出。
- `0xFB1E`／`0xFB5E`：兩個每 1500 ticks 的輪詢 callback，依 `0xA9DE()` 結果維持保持或重複脈衝；`0xFE1C` 在兩者間切換（500 ticks 後首次執行）。
- `0xFE6A` `f13_auto`：`cfg[9]` bits2..3 開啟且 `0x828C()` 為真時的自動模式（`GP+292` 種類、`GP+296` 起始時間，1500 ticks 後釋放）。
- `0xFD6A`：`GP+290` setter（值 3 為在 1／2 間切換）；`0xFDA6`：`GP+289` 開／關（開啟需 `0xD052()==4` 且 `0x10402()>8`）；`0xFDF6`、`0xFE08`、`0xFD5E`、`0xFD64`、`0xFDA0`、`0xFF44` 為其餘 setter／getter／清除。

`test.py`：以 `rv.py` 執行原始指令（callee 為邊界 stub；`0xFD3E`／`0xFDA6` 內對 `0xFBA2` 的呼叫以邊界記錄），與獨立 Python 模型比對 200,000 組、14 個入口全部覆蓋：事件序列與引數、送出的 frame 內容、回傳值、`GP+288..292`／`GP+296` 與 frame 最終值皆一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位依位元位置命名。僅離線靜態分析。

```sh
python -I experiments/v4160-fb1e-frame13-readable/test.py
```
