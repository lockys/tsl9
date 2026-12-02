# APP slot 0x40038 與 SDK candidate：離線有界證據

## 身分與方法

* APP：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，base `0x8000`，完整檔案 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。
* 候選 SDK carrier：`analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin`，base `0x40000`，完整檔案 SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`。這不是讀自原機的 resident；檔案 hash 不代表所有地址都是可用或已觀測的實體記憶體。
* `verify.py` 固定兩個完整檔案 hash、兩份既有反組譯 evidence hash，逐條核對 APP `0x171de..0x172b6` 與 SDK `0x433a8..0x43414` 所有記錄指令的真實連續機器碼。它核對 bytes，不獨立驗證既有反組譯文字或完整 CFG。

## APP 中的一個明確 callsite

在完整 APP 函式 `0x171de..0x172b6`，以下指令為實際檔案位元組：

```text
1720e b7070400  lui  a5,0x40
17212 9c5f      lw   a5,56(a5)   # READ32(0x40038)
17214 8297      jalr a5          # 透過該 word 呼叫；返回位址 0x17216
17216 8547      li   a5,1
17218 63e98706  bltu a5,s0,0x1728a
1721c 9307903e  li   a5,1001
17220 3375f502  remu a0,a0,a5
```

`0x17214` 是明確靜態 callsite，而非已觀測執行；此局部序列未設定輸入參數，無法憑此宣稱呼叫時 A0 的值或泛化完整 ABI。返回後使用 A0，當 S0≤1 時取 unsigned remainder 1001；S0=2 路徑 `0x17290..0x17296` 取 remainder 2001。callee 的傳回值語義和保存暫存器契約單憑 APP 並不確定。查找範圍是上述完整函式及其既有證據，**不是全 APP 窮舉**；不能排除其他直接或間接 callsites，也沒有宣稱動態可達。

## 候選 SDK 的一個完整函式及有界路徑

候選 carrier 的 `0x40038` 小端 word 是 `0x433a8`。以下語義只在假設原機安裝相同 resident、映射相同、可用 RAM/MMIO、callee 正常返回且無干擾時才能作條件式連結；這些條件均未由 APP 證明。既有 SDK 證據在 `experiments/tsl9-resident-range-random/evidence-v1.json`；官方 header 將相應項命名為 `tmos_rand`，名稱不是原機實測。

舉一條兩個 callback 均為零的路徑：`0x433a8` 建立 16-byte frame 並保存 ra/s0/s1；`0x433b4..0x433bc` 讀取 `0x4002420c`、寫零、執行 FENCE.I。`0x433c4` 讀 `0x20003210` 為零，`0x433e0` 讀 `0x200031e0` 亦為零，故跳過 `0x433d2` 的間接 callback。`0x433e6..0x43400` fresh-read `0x20002ec8`，寫入 `low32(old*214013+2531011)`；`0x43402..0x43412` 還原先前 MMIO word、再讀 state 至 A0 並還原保存暫存器返回。若任一 callback 非零，則經 `0x433d2` 呼叫，返回後重新讀 state、加上 callback A0，才執行上述 recurrence；callback 本身影響未封閉。中斷、重入及 alias 可改變 fresh-read 結果；MMIO 意義與 IRQ 原子性未證，不應認定為鎖或熵來源。

## 返回值流與兩條非零 callback 路徑

以下是對固定 bytes 的指令級閱讀，不依賴反組譯 evidence 的文字。以 `P = READ32(GP+84)` 表示每次重新讀取的指標，讀取不必相同：`0x171e6` 呼叫 `0x8440`，A0 為零則直接返回；否則檢查 `byte[P+3]&15`，等於 15 時呼叫 `0xabf2`，其 A0 為零則繼續；非零則檢查 fresh P 的 `byte[P+8]&16`，置位時再呼叫 `0x9fc2`，僅其 A0 非零才繼續。其餘路徑返回。繼續後 fresh-read `byte[P+3]&15` 至 S0，若等於 15 則置 1，再呼叫 slot；此前各呼叫與讀取可能改變狀態。

slot 正常返回且 S0 保持原值時，令 R 為返回 A0：S0≤1 得 `R%1001`、基數 2000；S0=2 得 `R%2001`、基數 3000；S0≥3 得 `R%5001`、基數 `5000*(S0-2)`。`0x17228` fresh-read P 的 `byte[P+4]&1`，置位才把餘數加至基數，否則餘數被丟棄。然後低 32 位乘 1000、unsigned 除 625，作為 A2；A0 為 `byte[GP+365]`、A1=1，經 `0x40058` 呼叫。返回後重新載入該表項，A0 再讀 `byte[GP+365]`、A1=2、A2=80，恢復 frame 後尾跳。這些僅描述參數流，不能命名目的、時間單位或下游效果；跨未知呼叫所需暫存器保持是條件而非原機 ABI 證據。

候選 `0x433c4` 先讀 word `0x20003210`：非零就直接以該值在 `0x433d2` 間接呼叫，**不讀** `0x200031e0`；為零才在 `0x433e0` 讀 `0x200031e0`，非零則以該值回跳至同一呼叫點。兩者都非零時第一個優先；第二個只在第一個為零時有機會使用。該處沒有設定 callback 輸入 A0，不能推定其參數。假設 callback 正常返回並保留後續使用的 S0/S1，`0x433d4` fresh-read `0x20002ec8`，加 callback 返回 A0 的低 32 位並寫回；接著 `0x433e6` 又 fresh-read，計算並寫入 `low32(x*214013+2531011)`。最後還原先前讀出的 `0x4002420c` word，再 fresh-read `0x20002ec8` 至 A0 返回。這些讀寫之間若有 callback、副作用、中斷或 alias，不可把所有 fresh-read 合併；callback 位址有效、返回及保存暫存器均未證。

`check_flow.py` 不使用 evidence listing：以 APP full hash 和既有逐 segment hash/source-map pin 載入稀疏候選，逐 byte 比對 slot 與兩段完整固定指令 bytes。負測直接修改 APP 每一 byte、slot／候選函式每一 byte，亦逐一刪除候選 bytes，並測 APP 截短；不僅依賴 full hash 擋 mutation。它是固定 bytes 守衛，不是獨立 ISA decoder、CFG 證明或語義執行測試。SDK header `original-dec2023/wchble_rom.h` 的 `tmos_rand` 型別名稱只適用候選 SDK，不證明原機 ABI。

## 重現及限制

`python -B analysis/slot-40038-offline/check_flow.py`：上述完整範圍固定 bytes 正負測。`python -B analysis/slot-40038-offline/verify.py`：正測固定兩個 full binaries、slot 與兩完整函式的 bytes；負測變更 APP/SDK、slot、指令，截短檔案及更改 evidence 均拒絕。這些是靜態完整性測試，不是執行或模擬語義測試。未使用 REA（此 session 未提供工具、shell 無 rea），未執行韌體、未連網、未碰硬體。不存在原機 resident 身分、執行時指標、callback 狀態或真實硬體效果之證明。
