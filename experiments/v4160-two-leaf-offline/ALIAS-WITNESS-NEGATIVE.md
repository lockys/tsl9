# Conditional alias witness：負向 controls

這測量的是 `alias_witness_probe.py` 建立的**修改後條件式診斷 gate**，不是正式 gate；不代表整合獲准、可燒錄、實機地址、ABI 或 relocation 語意獲證。兩個 witness 仍只是假設的未定義測試符號。

## 重現

```text
python -B experiments/v4160-two-leaf-offline/alias_witness_negative.py TOOL_DIR
python -B -O experiments/v4160-two-leaf-offline/alias_witness_negative.py TOOL_DIR
python -B -m unittest discover -s experiments/v4160-two-leaf-offline -p test_witness_inventory.py
python -B -O -m unittest discover -s experiments/v4160-two-leaf-offline -p test_witness_inventory.py
```

自行提供既有 LLVM 工具目錄。每個 case 在獨立的專案外暫存複本中重建；輸出 JSON 有 mode、退出碼、指定原因、核查結果和經遮罩的 gate stderr。`-O` 傳給外層及 case driver，gate 子程序仍以 `-B` 啟動，**沒有測到 gate 本身以 `-O` 執行**。沒有以 Python `assert` 作驗證。

## 注入與觀察

一般及 `-O` 各一次，兩次各 12 項（六個 case × C/C++）均 `verified: true`；正向 gate 退出 0，各負向 gate 退出 1 並命中以下指定原因。全部先通過既有工具／來源／manifest pins；負向不是把 pin 弄錯來取得拒絕。

| case | 在暫存複本中的實際變更 | C、C++ 的指定結果 |
|---|---|---|
| positive | 不注入 | 成功，143 inputs、72 aliases、9 remaining |
| extra-undefined | 編譯含 `negative_extra` 未定義讀取的 RISC-V C 物件，與一個已建物件 `ld -r` 合併，替換實際 aggregate input | 82 個名稱精確等於同 mode 的 positive 81 集合加 `negative_extra`；`Unexpected exact witness unresolved inventory` |
| missing-witness | 編譯 `tsl9_ab72_data` 定義並同樣合併，使原引用在 aggregate 中被解析 | 80 個名稱精確等於同 mode 的 positive 81 集合減 `tsl9_ab72_data`；同上拒絕 |
| wrong-alias | 僅改一次實際 `--defsym` linker 參數，指向另一個已有 target，保留用於檢查的原 aliases 字典 | 通過 pre-link undefined 檢查後，`Candidate alias or unresolved inventory changed` |
| swap | 檢查前交換實際 inputs 前兩項 | `Unexpected candidate object inventory` |
| duplicate | 檢查前以第一項取代第二項，總數仍為 143 | 同上拒絕 |

undefined controls 在原 143 input 清單檢查之後、aggregate link 之前替換其中一個路徑，確保對真正 linker input 注入，而非改寫 Python 的 `unresolved` 集合。額外控制物件皆用 C 編譯；C/C++ 指的是其餘 candidate graph 的兩種模式。missing-witness 是**提供定義使其不再 undefined**，不是刪掉引用或測試所有缺失方式。每次執行先分別擷取成功的 C、C++ positive aggregate 記錄作為各自基準，要求每個 mode 恰有一筆、81 個不重複非空字串；negative 記錄也檢查唯一性、mode、類型與數量後，逐項精確比較，缺漏、重複、錯 mode 或其他成員替換均不通過。`test_witness_inventory.py` 以合成資料測試兩種 delta 中其他成員的等量替換，以及缺漏、重複、錯 mode 和錯格式；這是比較器測試，不是在真實 linker 額外注入替換。基準是當次 positive 而非外部獨立符號真值，兩種 mode 即使碰巧相同仍各自擷取。

wrong-alias 測的是 linker 結果與保留的預期映射不一致；**未測** compact mapping 本身被同步改錯的情況，也不能證明映射的真實語意。swap／duplicate 測診斷 gate 的輸入清單檢查，因被拒絕而沒有把這些錯誤清單交給 linker。正向檢查 gate 返回結果，並依賴 gate 自身的逐項檢查；本 wrapper 沒有重新實作原 probe 的全部輸出紀錄交叉核對。

## 信任與邊界

沿用 upstream：`integration_attempt.py` 在自身 source pin 檢查之前 import helper；即使本 wrapper pin 直接 probe，也不是封閉、先驗可信的 import chain。工具 hash 不證明工具來源或依賴可信；工具、ELF parser 和 helpers 仍在信任邊界內。所有改動及生成物僅在自動清理的隔離暫存複本；未連設備、未動原 BIN／正式來源、未提交。
