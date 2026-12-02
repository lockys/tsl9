# v4.1.60 dispatch 共享 RAM 串接

`test_shared_dispatch.py` 將既有 `after_821e.c` 與 `after_provider_12a50.c` 分別編譯為 C11 和 C++17，再依序串接全部四種語言配對。兩個指令 oracle 分別沿用 `test_after_821e.py` 的固定 opcode 白名單直譯器和 `test_after_provider_12a50.py` 的有限位元欄位解碼器；全檔 BIN 長度與 SHA-256 皆核對，後段解碼結果亦逐項核對。這不是獨立的第三套語意證明，手寫前段白名單與模型可能存在共同錯誤。

從 0x12a26 開始，先比較首段暫存器投影、有序存取及整份 sparse byte RAM。只有投影走到間接呼叫時，才假設目標正常返回，並在返回邊界注入選定的 sp、s0、a2 和 RAM 寫入；此處不證明目標有效或會返回。接著從 0x12a50 執行後段，兩模型使用同一份合成 RAM。比較完整後段整數暫存器、PC、事件及 RAM，並明確核對 0x18ca4 入口 a0=0x40006400、a1=返回 sp+12（32-bit wrap）、a2=返回 a2、ra=0x12a5e。其他被追蹤暫存器沿用呼叫前值，未投影的暫存器以零填入；這些均是測試輸入限制，不是 provider 行為證據。return 與 direct 路徑不注入、不執行後段。

固定種子 2400 組涵蓋三分支、修改後 sp/a2、覆寫原 saved ra/s0、stack/record/常數位址 alias、未對齊及位址 wrap。覆寫 saved ra/s0 的效果保留在共享 RAM，但後段不讀取記憶體，因此尚未驗證跨邊界讀回；測試止於下一呼叫入口，**不執行**該呼叫返回後的 restore。預期與實際共用同一注入程式，無法獨立驗證注入程式本身。另在暫存目錄實際編譯 C11 和 C++17 provider 突變體（a1 改為 sp+16），要求組合差分偵測失敗；並非只修改 oracle 或比對字串。

```text
python experiments/v4160-record-dispatch-entry-next/test_shared_dispatch.py
python -O experiments/v4160-record-dispatch-entry-next/test_shared_dispatch.py
```

本機兩模式均通過；MSVC 初始化報告缺少 vswhere.exe，但編譯、連結及執行成功。所有編譯產物位於臨時目錄。此模型只到呼叫邊界，不假設 provider 的 ABI、內部行為、硬體記憶體映射或設備允許 wrap/未對齊存取；不模擬 fault、中斷或 0x18ca4 的行為，不接設備。
