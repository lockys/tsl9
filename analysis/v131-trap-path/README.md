# V1.31 缺字讀取的條件式 trap 靜態追查

## 固定範圍及結果

此處將 **ID2966 V4.1.60 APP** 與公開的 **WCH V1.31 SDK 候選**作條件式串接，並非證明實機 resident 相同。`check.py` 實際讀取下列原始資料並核對 SHA-256：

- `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76,800 bytes，`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，以 APP base `0x8000` 解讀。
- `analysis/v131-startup-source/wchble_rom.hex`，`11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5`；逐記錄解析，主段 SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`。來源與缺口細節見 [V1.31 source](../v131-startup-source/README.md)。

**可確定的有界靜態路徑**：APP reset 在 `0x18710..0x1871c` 形成 `0x8038 | 3 = 0x803b`，寫 `mtvec`；經 `0x18720` clock call 正常返回後，`0x1872c` 寫 `mepc=0x9008`，`0x18730` 以不產生 link 的 JAL 跳到 `0x40000`。V1.31 候選入口跳至 `0x6de7e`，在正常 seed 與第一段 copy 完成後，第二段 copy 的第 35 次從來源 `0x6eb2c` 讀 word，待寫 `0x20002ef8`。seed 實際完成且 RAM 指令可見等前提下，讀取指令位於 `0x20000016`，其來源 bytes 對應 `0x40286`。完整 HEX 沒有記錄 `[0x6eb2c,0x6eb30)`；這不是實際讀取 fault 的證據。

針對候選 entry、initializer、seed helper 的完整有界指令流，檢查器確認無其他 CSR 指令，唯一系統指令為後續的 MRET。故在上述路徑中，若 clock、異步事件及其他未納入程式沒有改寫 CSR，條件式繼承的 `mtvec` 為 `0x803b`；不能由此宣稱實機當時 CSR 一定是此值。clock 被呼叫但此檢查未封閉它及所有異步路徑。

## handler 邊界：不能推定命中哪個

以既有 [青稞 V4 官方模式對照](../../experiments/tsl9-qingke-v4-vectors/README.md) 為**架構前提**，mode 3 的已記錄中斷表使用 `0x8038 + 4 × 編號` 的絕對地址表項，仍需實際核實核心、PFIC、重映射與執行狀態。APP 原始首四 word 為 `0x8000, 0, 0x18738, 0x1873c`；`0x18738` bytes `73 00 20 30` 是 MRET，`0x1873c` bytes `01 a0` 是壓縮自迴圈。表 word 5 為 `0x8448`，但官方候選 enum 將編號 5 稱作 Ecall_M_Mode，**不能把標準 RISC-V load access fault 的 mcause 5 直接當成此中斷表索引**，更不能因此斷言 fault 進入 `0x8448`。

目前未有足夠針對此核心的同步 load fault 分派規則、fault 分類及實際控制狀態證據，無法證明走 `0x18738`、`0x1873c` 或其他 handler，也無法證明會重試、返回或停住。需取得可核對的同步異常分派原始規格及其優先權／重映射條件，並分別證明設備核心、resident、執行時 CSR 和記憶體狀態。缺失 HEX 資料不等於不可讀；也沒有宣稱 trap 發生。後續清零不能消去先前讀取要求。

## 重跑及負例

```sh
python -B analysis/v131-trap-path/check.py
python -B analysis/v131-trap-path/test_check.py
```

檢查重用 `reuse/check-reuse.py` 的實際 RISC-V raw operands gate 及 `source/inspect-source.py` 的候選指令 gate，檢查表項及目標指令 bytes。測試對真實 bytes 作記憶體內變造：APP/HEX 整體 hash、mtvec OR/CSR、handoff、表指標及目標、copy helper、尾段缺失與假裝缺字有記錄，均應拒絕；operand 負例直接呼叫 operand gate，並非只依賴外層 hash。這是靜態驗證，不執行或模擬目標、沒有讀取設備或刷機，也不輸出可刷映像。
