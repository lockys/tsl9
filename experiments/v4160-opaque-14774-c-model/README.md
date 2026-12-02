# 0x14774：條件式 58-byte C 語義模型

只對既有候選 `[0x14774,0x147ae)` 的完整 58 bytes 建模；由假定入口執行到 **外部 edge 0x14736** 為止，不執行下游。地址以檔案基址 0x8000 映射，並非證明實際載入、入口可達、單入口或呼叫 ABI。整段沒有條件 branch，因此不存在要列舉的兩個條件出口；最後的 `c.j` 只有一個出口，0x147ae 不是它的 fallthrough。例外及中斷可能另外改變控制流，不納入模型。

原 BIN 長 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；檔案偏移 `[0xc774,0xc7ae)` 全 bytes 固定。對照來源 `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` 全檔 SHA-256 `b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08`，僅做來源快照，不作 opcode 或 ABI 證據。原始 bytes 和逐條反彙編亦見 `experiments/v4160-opaque-fourth-semantic/README.md`；可只讀使用 `C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "pd 20 @ 0x14774" <BIN>` 交叉檢視。`verify.py` 另檢查 32-bit 指令欄位、壓縮編碼和 c.j 立即數。

| PC | bytes | 精確效果 |
|---|---|---|
|14774|83474103|lbu a5,[sp+52]|
|14778|03473103|lbu a4,[sp+51]|
|1477c|a146|c.li a3,8|
|1477e|a207|c.slli a5,8|
|14780|d98f|c.or a5,a4|
|14782|2312f102|sh a5,[sp+36]|
|14786|83476103|lbu a5,[sp+54]|
|1478a|03475103|lbu a4,[sp+53]|
|1478e|5010|c.addi4spn a2,sp,36|
|14790|a207|c.slli a5,8|
|14792|d98f|c.or a5,a4|
|14794|2313f102|sh a5,[sp+38]|
|14798|83478103|lbu a5,[sp+56]|
|1479c|03477103|lbu a4,[sp+55]|
|147a0|9305200d|addi a1,zero,210|
|147a4|a207|c.slli a5,8|
|147a6|d98f|c.or a5,a4|
|147a8|2314f102|sh a5,[sp+40]|
|147ac|69b7|c.j 14736（位移 -118）|

## 合約與限制

輸入為全部 32 個 RV32 暫存器（x0=0，sp=x2）及呼叫者提供的 frame 57 bytes；實際讀 `[sp+51,sp+57)`，以 little-endian 依次寫 `[sp+36,sp+42)`。輸入的 a1–a5 均在讀前覆寫；其餘寄存器保留。輸出 frame 其餘 bytes 保留，a5 為最後組合值，a4 為原 offset 55，a3=8、a2=sp+36、a1=210，PC=0x14736。沒有 ABI 推測或 frame bytes 的預設真值。

此模型假設 sp 是偶數，`sp+56` 不溢出；六次 load 與三次對齊 halfword store 在一般 little-endian 記憶體成功，無 fault、非同步中斷/並行修改、volatile/MMIO 副作用或特殊記憶體映射。這些是前提而非已觀察的 target 狀態。offset 36..41 和 51..56 不重疊；假設不同地址無硬體別名、外部別名未於片段中干預。C 的 r[32] 與 frame[57] 必須是有效可寫且不相交的物件；不模擬其他地址、stack 配置、指令取址 fault、特權或中斷，不宣稱 C 執行等於原位執行或完整固件。模型結果對應成功路徑的最終狀態，不提供逐指令中間觀察。

## 可重現驗證

執行 `python -B experiments/v4160-opaque-14774-c-model/verify.py` 及 `python -O -B experiments/v4160-opaque-14774-c-model/verify.py`。C11/C++17 分別編譯模型與資料流公式 oracle：從 model 執行前的原始 frame 和暫存器快照推導預期 struct，對三組各以 `out16 = lo | hi*256` 算出值，再分別以遮罩取兩個 store byte；比較全部 registers、frame 與出口。這只是同一人工解讀的不同表達，並非完全獨立的 ISA oracle，也不是與 target 的 differential；共同解讀錯誤仍可能同時影響兩者。

三組各測 65536 個 pair，合計 196608 個合成輸入；每組只有所選 pair 窮舉，其他 bytes 由同一 n 決定而彼此相關，sp 僅測 `0x20000000` 與 `0xffffffc0` 兩值，並非全輸入域或六維完整窮舉。

實際重新編譯八個 mutants：a3、a1、出口、load source、store offset、endianness、shift、register preservation。各預期 exit 1、空 stdout；stderr 精確為 `failure pair=0 value=N\n`（僅正規化 CRLF），endianness 的 N=1、shift 的 N=256，其餘 N=0。正確模型預期 exit 0 和空 stdout/stderr。任何編譯失敗、其他錯誤或 crash 都不是預期 mutant rejection。

每次編譯後先由固定 SHA-256 的 host guard 確認格式/架構，再啟動，執行後再核對 header 與全檔 hash。另以合成 RISC-V ELF 對 guard 做拒絕測試，並檢查呼叫 runner 前即拒絕。guard 和 compiler helper 的 bytes 讀一次、驗 pin 後直接載入；最後比較這些 bytes、BIN、對照 source 與模型/測試快照。編譯器、Python、動態依賴與宿主環境仍可信，這不是 OS 沙箱或並行 TOCTOU 防護。臨時目錄設定 TMP/TEMP/TMPDIR；不修改 BIN、src 或舊實驗。所有檢查成功仍輸出 `model_checks_passed:true, passed:false` 並 exit 1；錯誤則 stderr 輸出 `model_checks_passed:false, passed:false` 並 exit 1。未執行 firmware、模擬器或硬體，也沒有 commit。
