# 1AB44 比較參數與 callback 主體：離線靜態核對

## 身分與結論

固定原廠 decoded APP `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，offset 0 對應 `0x8000`。固定既有反組譯 `analysis/incoming-protocol-2026-10-24/evidence.json` SHA-256 `3e3cc552e1f1787ab431f97ca42c8a8f05e25008495b135fd10be51e7b99049b`；每筆反組譯的 bytes 均與原檔逐條比對，並固定關鍵語義。反組譯語義本身仍是分析結果，不是獨立 ISA 執行。

`0x1ab44` 的 `f1 ff` 為 little-endian `0xfff1`。另一比較值**不是 callback 直接傳入的數字**：它來自 incoming `a1` 所指物件的 `+4` word 所指位置的 unsigned halfword。若原初始化後 `GP+36` 仍為 `0x1ab44`，這兩個 halfword 相等、且後續 handle 也相等，才進入主體。`0xfff1` 和 `0x2902`、兩 byte type、註冊資料及 callback 表的組合支持「GATT UUID」候選解釋；單一數值本身不足以確立 UUID、物件型別或實際 BLE 行為。`a1` 的上游生成者與實際呼叫者在此未閉合。

## 符號表（描述性名稱，不是原廠符號）

| 名稱 | 靜態位置與依賴 |
|---|---|
| callback_table | `0x19dfc`: 三個 word `[0, 0x888c, 0]`；只是表格內容，不證明誰呼叫 |
| incoming_attribute | 入口 `a1`；`+8` byte 的 bit 32、`+0` byte、`+4` 指標、`+10` halfword 分別被讀取 |
| incoming_type16 | `0x88a6` LW `a6=[a1+4]`，`0x88b0` LHU `[a6]`，`0x88b4..b6` 零延伸；需指標可讀 |
| candidate_type16 | `0x88ce` LW `[GP+36]`，`0x88d0` LHU 所指值；reset 資料 `0x1ab84` 是指向 `0x1ab44` 的 word。copy 指令與指標可能被改寫的限制見 [前置證據](../tsl9-carrier-1ab44-flow/README.md)及 [writer 限界](../tsl9-carrier-1ab44-followup/README.md) |
| matched_handle | `0x88d8` incoming `[a1+10]` 與 `0x88dc` `[GP+42]` halfword 比較；不證明 live handle 值 |
| payload / length / context | 主體 `0x8900..04` 保留入口 `a0→s3`、`a2→s4`、`a3→s2`；逐 byte 由 `s4+s0` 讀取，迴圈界限為 `s2`。具體 ABI 名稱僅為角色推論 |
| parser state | `GP+156` 狀態、`GP+160` 前次時間值、`GP+164` 命令 byte、`GP+165` 累加 byte、`GP+138` 索引、`GP+142` 長度；跨呼叫狀態與其他 writer 未閉合 |
| payload buffer | `0x8a12..16` PC-relative 形成 `0x2000b9d8`；`0x8a3a..3e` 形成同址。主體按索引寫入，該 RAM 是否有效、別名及生命週期未知 |
| time helper | `0x8906` 直接呼叫 `0x81b0`，用返回值減 `[GP+160]` 並與 299 比較；無假設時鐘單位或 callee 實作 |
| downstream | `0x8a48` 直接呼叫 `0x14056`；當時 `a0=原入口a0, a1=[GP+164], a2=0x2000b9d8, a3=[GP+142]`。呼叫指令存在不代表實際 dispatch 或後續作用 |

## 操作流程與條件

1. `0x888c..8894` 若 `[a1+8]&32` 非零，回 8；否則 `[a1+0]` 不等 2 回 0。
2. `incoming_type16==0x2902` 走 `0x88be..88c8`：從 `0x40144` 讀動態 target，`a5=1` 尾跳；不讀 `0x1ab44`。不能假設該 slot 的 installed 實作。
3. 否則比對 `incoming_type16` 與 `[ [GP+36] ]`；不等回 0。相等後比較 handle，不等也回 0。這只是一個進入主體的篩選值，沒有證據說 `0xfff1` 傳入主體。
4. 主體先呼叫 `0x81b0`，時間差無號大於 299 時清狀態，再更新時間值；對入口 buffer 的每個 byte 操作。狀態 0/1 分別尋找 `55 7f`；接著保存 command、累加值、組合兩 byte 長度。長度 0 跳至校驗狀態；1..1040 進入資料收集；超過 1040 清狀態。收集時只在索引 <=1039 寫 buffer，更新計數，完成後進入校驗。校驗 byte 等於累加 byte 時才到直接呼叫 `0x14056`；不匹配或其他狀態清狀態。這是依正常控制流、有效記憶體且無干擾的局部解讀，不保證呼叫成功或封包語義。

## 重播與界限

`python experiments/tsl9-fff1-parameter-body/verify.py`：核對兩個完整 hash、指標、資料、表格、callback 連續 153 指令及關鍵操作，14 個局部 byte mutation、1 個語義 mutation 均停用整體 hash 並須拒絕，另測 1 個整體身分 mutation。局部測試是 witness 防變更測試，不是 parser 模擬、CFG 完整性或上游 caller 證明。完整 callback CFG 與 reaching definitions 的先前分析見 [CCC write](../tsl9-resident-gatt-CCC-write/README.md)。所有結論不假設實際 dispatch、resident 綁定、記憶體不變或硬體狀態；未執行 target、未刷寫、未建立韌體。
