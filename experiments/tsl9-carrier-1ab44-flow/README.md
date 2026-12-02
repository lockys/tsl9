# carrier 1AB44：條件式兩 byte 讀取

此離線實驗選擇 31 個 opaque carrier 中 `[0x1ab44,0x1ab48)`；非跳轉表。固定原廠 decoded APP 長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，offset 0 對應 PC `0x8000`。

固定指令見 `verify.py` 的完整 witness：reset 的 `0x186aa` AUIPC/ADDI 形成 GP `0x20004000`，`0x186ba` 形成來源 `0x1ab60`；`0x186c2..0x186de` 的 unsigned 邊界、LW/SW、每次加 4 迴圈在正常執行下複製 `[0x1ab60,0x1abe0)` 至 `[0x20004000,0x20004080)`。其中 `0x1ab84` 的絕對 little-endian word 是 `0x1ab44`，複製到 `GP+36`。這是明確的原廠絕對位址參考，不是 carrier 中的跳轉表。

另一段指令 `0x88ca` 設 a4=GP，`0x88ce` 從 `GP+36` 載入指標，`0x88d0` 對該指標 LHU，`0x88d4` 將讀值與 a6 比較。**僅當 reset 複製後該 RAM 指標未被改寫，且控制流走到此讀取時**，讀取範圍為 `[0x1ab44,0x1ab46)`，值 `0xfff1`；carrier 剩餘 `[0x1ab46,0x1ab48)` 的兩個零不在此讀取範圍。callback 前置守衛與 CFG 的獨立既有證據見 `experiments/tsl9-resident-gatt-CCC-write/verify-v1.py`；reset 後存在其他呼叫，沒有證明 RAM 指標不變或實際執行。

可重播：`python experiments/tsl9-carrier-1ab44-flow/verify.py`。程式核對原始整體 hash 與指令/指標/資料 bytes，計算兩個 PC-relative 位址、32 次複製的對應、條件讀取範圍；13 個合成 mutation 分別破壞位址、邊界、copy、reader、指標、資料或整體身分並須拒絕。局部 mutation 停用整體 hash，確保由局部 witness 拒絕；它是固定指令證據檢查和有限算術模型，非 ISA 模擬、全域引用掃描或實機測試。

先前 `experiments/tsl9-gatt-uuid-original-coordinate/` 已有兩 byte FFF1 候選結構的原位診斷；本次不修改正式 source/carrier：剩餘兩 byte 的用途及其他讀者未證明，不能將四 byte 整段命名為 UUID 結構或 padding。未產生映像、未執行目標、未操作硬體。
