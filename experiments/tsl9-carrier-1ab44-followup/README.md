# 1AB44 後續比較與 GP+36 writer 邊界

離線靜態證據；參考 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，檔案 offset 0 對應 `0x8000`。前置 reset copy 與指標來源的固定指令及負測見 [`../tsl9-carrier-1ab44-flow/`](../tsl9-carrier-1ab44-flow/README.md)。此處不假設它在讀取時仍未被改寫。

## 實際下游用途：比較，不是直接傳出

在可讀有效指標、正常控制流及原初始化的 `GP+36` 仍為 `0x1ab44` 條件下，`0x88d0` LHU 得 `0xfff1`。`0x88d4` 將它與先前從 `*(a1+4)` LHU 並零延伸的 `a6` 比較；不等則至 `0x88a2` 回傳 0。相等仍須 `0x88d8..0x88e0` 比較 `*(u16 *)(a1+10)` 與 `*(u16 *)(GP+42)`，相等才進入 `0x88e4` 之後的 callback 主體。這個讀值用於選擇是否進入主體；不能推定它本身被傳到主體、寫入、送出，或據此推定完整資料語意。

前置條件也重要：`0x888c..0x8894` 的 bit 32 為真直接回 8；`0x8898..0x88a4` 類型不等於 2 則回 0。類型 2 的前一比較若等於 `0x2902`，走 `0x88be..0x88c8` 的 indirect tail 而不執行 1AB44 讀取。既有完整 callback CFG、register reaching definitions、候選 CCC 分支及實際 458 bytes 證據見 [`../tsl9-resident-gatt-CCC-write/`](../tsl9-resident-gatt-CCC-write/README.md)。進入主體不代表後續處理成功或實際執行。

## GP+36 初始化後可能 writer

`verify.py` 在整個原始 APP `[0x8000,0x1ac00)` 每個兩-byte對齊起點檢查四-byte window：標準 RV32 `sb/sh/sw` 直接以 GP 為 base、寫入範圍與 `[GP+36,GP+40)` 相交，結果 **0**；標準 `addi rd,gp,imm` 的 imm 在 `[33,40)` 結果 **0**。掃描包含資料和重疊解碼，故命中本身不必是可執行指令；這也不是 CFG 或完整 ISA 解碼。其他 immediate 加後續偏移、間接指標、壓縮／vendor store、resident、IRQ、DMA 均不被排除。

另列出全影像符合 `addi rd,gp,0` 的四個原始編碼：`0x87fc`（後續讀 GP+42 並以 s1 為目的寫 halfword，不是直接寫 GP+36 的證據）、`0x88ca`（此處 reader）、`0x8fc8`（傳 GP 給 slot `0x40130`），以及 reset 的 `0x186c2`（copy destination，確實初始化 GP+36）。特別是 `0x8fc8` 是需追蹤的**可能間接 writer 入口**而非已證實寫入 GP+36：既有 [`../tsl9-resident-gatt-registration/`](../tsl9-resident-gatt-registration/README.md) 靜態證明 APP 給 `A0=GP,A1=4,A2=16,A3=0x19dfc`，slot 對應候選 resident `0x4cf22`，其候選註冊有 handle 更新；候選 ROM 身分、所有別名與 GP+36 寫入均未證實。不能由沒有直接 store 推論指標終身不變。

## 重播與限制

`python experiments/tsl9-carrier-1ab44-followup/verify.py` 固定整體 hash、callback 連續 prefix、資料及指標 bytes，執行上述 raw scan，核對四個 GP copy；有限前置條件模型含 6 個分支正負例、store overlap 邊界 5 例、8 個局部 mutation 和 1 個整體 hash mutation。局部測試刻意停用整體 hash，以檢查局部 witness。模型不是 ISA 模擬或實機執行；prefix bytes 與人工列出的 branch 意義須搭配上述既有完整 CFG 證據，不是全域路徑或 writer 封閉證明。未刷硬體、未執行 target、未建立新韌體。
