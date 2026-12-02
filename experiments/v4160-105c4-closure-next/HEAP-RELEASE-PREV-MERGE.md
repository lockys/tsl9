# 離線 reference heap：前塊合併片段

僅為合成入口 `0x2000019c` 的孤立 RV32 路徑；依條件式 Xwchc 解讀，不證明裝置映射、實際指令集或實機執行。先驗證既有 carrier、heap identity 與各層 ledger。本層涵蓋 `0x19c..0x1b0`，含 branch，停在目標前。

記憶體按指令即時處理，順序為：`lhu [a3+4]`；`sw a7,[a3]`；`sh a1,[a3+4]`；`sh a4,[a2+6]`；`lw a4,[a5]`。算術為 RV32 環繞，halfword store 截低 16 位，後讀可觀察前寫及 alias 覆蓋。每個成功指令才提交 trace 和 PC；fault 保留先前提交，backend 自身部分副作用不回滾。

`0x1b0` 比較新讀得 a4 和 t1，相等停 `0x1d8`，否則停 `0x1b4`。前層 `0x198` flag 為零可接此合成入口；非零跳 `0x1ae`，不能套用本片段。`0x1b4` 可人工交接現有 `heap_release_next_branch`，其入口模型預設包含另一條上游路徑，測試以替代上游 run 建立邊界，不代表端到端已證明。`0x1d8` 亦有後續既存模型，但其前置條件與同地址不同來源必須另行核對，不自動串接。

測試以獨立常數檢查全部暫存器、trace、events、完整 byte map、分支與 alias；檢查每個記憶體存取的 fault、短長讀、部分寫及 alignment，重算 carrier/heap SHA-256，逐 byte 測本層 ledger mutation。後端可自行產生副作用，本模型不宣稱硬體 fault 原子性。

執行：在本目錄 `python -m unittest test_heap_release_prev_merge -v` 與 `python -O -m unittest test_heap_release_prev_merge -v`。不連設備、不修改原始資料。
