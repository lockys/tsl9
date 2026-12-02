# 0x8fc8 註冊與 GP+36：離線條件式追查

## 結論

以 APP 的 reset 初始表格未被改動、正常呼叫、GP 穩定、slot 的實際實作及 QingKe 指令語義與此 WCH reference 相同為前提，reference 的 **handle 迴圈本身不會寫 GP+36..39**：它對四筆分別寫入 GP+10..11、+26..27、+42..43、+58..59。這不是註冊呼叫的完整不寫入證明：分配器、記憶體服務、callback、別名、並行 IRQ/DMA、錯誤指標等均須另外約束；尤其若分配器返回與 GP+36 重疊的節點，reference 的其他 store 亦可能覆蓋。也未證實原機 slot 內容或呼叫實際執行，不能把 SDK 等同原機，更不能據此宣稱指標在 reset 後終身不變。

## 固定證據與推導

* APP `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`8fb8: 83270413 lw a5,304(s0)`；`8fbc: 97160100 auipc a3,0x11`；`8fc0: 938606e4 addi a3,a3,-448`；`8fc4: 4146 li a2,16`；`8fc6: 9145 li a1,4`；`8fc8: 13850100 mv a0,gp`；`8fcc: 8297 jalr a5`。既有完整 CFG/reaching-def 證據見 [`tsl9-resident-gatt-registration/verify-v1.py`](../tsl9-resident-gatt-registration/verify-v1.py)：`s0=0x40000`，故從 `0x40130` 讀取動態 target；參數 `(GP,4,16,0x19dfc)`。本驗證器固定這些指令，並不重跑整個 CFG。
* WCH 公開同版存檔 `analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin` SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`，其 `0x40130` word 為 `0x4cf22`。其來源 HEX SHA-256 `11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5`；與稀疏 HEX 對照的既有重播及來源限制見上述 registration 證據。這是 reference slot，不是 installed ROM 的讀取。
* `4cf3e: 2ac6 sw a0,12(sp)` 保存表格指標，`4cf46: 6c84 qk.c.shsp a1,8(sp)` 保存筆數，`4cf4a: eff09fed jal 4ce22`。在 core 通過 UUID、key size、handle 空間及節點分配等前置守衛後：`4cec0: 1e20 qk.c.lhu a5,0(s0)` 取筆數；`4ced2: 636bf702 bltu a4,a5,4cf08` 控制迴圈；`4cf08: 5040 lw a2,4(s0)` 取表格；`4cf0a: 13154700 slli a0,a4,4`；`4cf10: 2a96 add a2,a2,a0`；`4cf12: 36a6 qk.c.sh a3,10(a2)`。故每次寫兩 byte，起點為 table+16*i+10，i=0..3。早期失敗則此迴圈不執行或未走到，不能推斷註冊成功。
* reset copy 與四筆初始化既有分析見 [`tsl9-carrier-1ab44-flow`](../tsl9-carrier-1ab44-flow/README.md) 及 registration 證據；其中第三筆的 value pointer 正是 GP+36，handle 則位於 GP+42。上述結論不依賴對 value pointer 所指資料長度的猜測。

## 重播

`python experiments/tsl9-gp36-registration-offline/verify.py` 唯讀固定 APP、candidate 及已固定的反組譯 evidence（SHA-256 `1085315443ee0b950e48747a2df1814f30af97ec0d29f1ecc52a7840c904ae1f`），比對兩個函式所有 evidence 指令實際 reference bytes 和重要語義、slot、初始化資料。算術測試包括原表不重疊、假設表格偏移 +10 或 +26 時可重疊、相鄰不重疊；四項 APP/reference/evidence 位元突變應被 hash 拒絕。正例是**假設別名模型**，不是觀測到的原機行為；測試不是 ISA 模擬，也不驗證外部 callee 的副作用。未連線裝置、未刷寫。
