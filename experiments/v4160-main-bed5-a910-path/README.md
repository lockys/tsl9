# 0xA910 → 0x2000BED5：限定靜態前驅

離線、自包含 Python 靜態模型；不載入其他實驗。基準為指定 main commit `d6e2391030eee86cc73426c206c47c7750e00c57`，對照其 `src/native/receive/record_field_transitions.c`，但以 BIN 原始位元組為依據。BIN 路徑為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，線性映射 base `0x8000`。本地 HEAD 不必是該 commit；模型無 Git 依賴。驗證須提供此既有 BIN，沒有將 BIN 複製進實驗。

固定半開視窗 `[a7e2,a7f2)`, `[a84c,a850)`, `[a8a6,a8aa)`, `[a8ec,a914)`。完整比對各視窗後，另檢查所選 branch 的 opcode、條件、寄存器與目的地，以及兩次 LBU 和 SB 的欄位與有效位址；其他指令含義由固定 bytes 的人工解讀支撐。不是通用反組譯器或 ISA 模擬器。

## 一條從 A7E2 出發的限定路徑

1. A7E2 設 a5=1，A7E4/A7E8 分別把 a3/a4 截成低 8 位。A7EC 不跳、A7F0 跳 A84C，要求 **a2=0**。
2. A84C 無號 `a5 >= a3` 跳 A8A6，A8A6 無號 `a5 >= a4` 跳 A8EC；因此原 a3 和 a4 的低 byte 均 <=1。
3. A8EC/A8F0 從 `0x2000BEDC` 載入 byte `x`。A8F4 若 x=1 直接到 A8FE；否則 A8F8 設 a5=7，A8FA 只有 x=7 才落入 A8FE。因此此選定前驅的必要且充分局部條件是 **x∈{1,7}**。兩條邊匯合前 a5 不同，但 A906 都重設為 3。
4. A8FE/A902 從 `0x2000BED5` 載入 byte `y`，A906 設 a5=3，A908 在 y=3 時跳至 A7F8；y≠3 時落入 A90C，A910 的 SB 將 3 寫到 `0xA90C+0x20001000+0x5C9 = 0x2000BED5`。

這是 **從指定入口沿指定邊** 的條件，不是全局必要條件：未排除其他入口或前驅。結論以成功的記憶體操作、相應指令順序及無非同步寄存器干擾為前提；`x`、`y` 是各自讀取時的觀察值，不假設記憶體未變，也不保證寫後值持續。沒有證明狀態可達、全局 writer 完整、物件身份或實際硬體行為。

## 驗證

```
python -I -B experiments/v4160-main-bed5-a910-path/test_model.py
python -I -OB experiments/v4160-main-bed5-a910-path/test_model.py
```

測試包含影像身分拒絕、所有固定視窗每個 bit 的 mutation 拒絕（停用整檔 hash 以獨立測視窗）、branch 欄位 mutation、路徑條件與邊界／無效輸入。視窗精確比較拒絕 mutation 不等於證明所有 mutation 的語義差異。`-O` 下使用 unittest 而非可被優化移除的 assert。未執行 target、C、compiler、ISA simulation、hardware、config 或 network；未修改既有檔案。
