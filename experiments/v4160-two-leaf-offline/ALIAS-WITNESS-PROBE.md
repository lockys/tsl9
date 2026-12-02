# Conditional alias witness probe / 條件式 alias witness

這是離線診斷，不是原正式 gate 通過、整合核准、可燒錄映像、實機地址或 ABI 證據。兩個 `tsl9_ab72_data`、`tsl9_b3da_data` 僅作尚未定義的測試 witness；沒有替它們提供定義或地址。既有 layout 的假設值並未用於這個 aggregate link。

## 方法

`alias_witness_probe.py TOOL_DIR` pin 既有 `integration_attempt.py`，沿用它的工具、來源、轉換及 manifest pins 和隔離暫存複本；依 inventory probe 的方法，在複本 gate 中選取單一語言並嚴格檢查 143 個有序、唯一的輸入，取代原本 140 個輸入計數。保留其餘既有 gate 檢查。只有在 undefined **精確等於** 72 個 compact-map aliases、原本七個 expected 符號和兩個 witness 的不重疊聯集（81 個）時，才將兩個 witness 加入複本中的 expected 集合，繼續原本 aggregate/alias link 和原有檢查；它們仍保持 undefined。輸出包含完整 81 個名稱、72 個 alias 各自 target 與 link 後 section index/value、以及剩餘九個名稱。原 gate 亦逐一核對 alias 和 target 的 index/value；這些是可重定位物件中的關係，並非實機地址。若任何階段失敗，不繞過；兩種語言分別執行並報告失敗，最終非零退出。

重要信任限制：`integration_attempt.py` 在自身 source pin 檢查之前 import helper；本 wrapper 只在執行前 pin 了該直接腳本，並沒有建立封閉、先驗可信的 import chain。既有 pins 也不能證明工具或所有依賴可信。

## 實測 / Observed results

在既有已 pin LLVM 工具目錄，以 Python `-B` 普通模式及 `-B -O` 各執行一次；兩次皆退出 0。`-O` 僅作用於外層 probe，子 gate 以 `python -B` 啟動。每次的 C 和 C++ 均各自退出 0，143 個有序物件、81 個精確 pre-link undefined、72 個 alias 的實際 target 對照以及 link 後九個 undefined 均通過檢查。四個語言執行均無報告失敗；完整逐項紀錄由 probe 的 JSON 輸出提供，不把計數當成 target 核實的替代。本 probe 尚未加入錯誤 undefined、錯誤 alias target 或輸入順序的負向控制。

**English:** Both normal and optimized Python runs completed successfully for C and C++ independently under the conditional witness assumptions. The original unmodified gate was not passed by this experiment; no device address, ABI, or deployability is established. The upstream pre-pin import trust limitation remains.

所有產物限於自動清理的專案外暫存目錄；未改原腳本、原 BIN 或 source，未連設備、未提交。使用者應自行指定本機既有工具目錄；報告不記錄個人路徑。
