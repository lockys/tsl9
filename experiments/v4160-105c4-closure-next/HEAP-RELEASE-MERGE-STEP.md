# Release merge continuation（離線、條件模型）

本階段繼承受限入口鏈，只在 `0x200001c2` 的零分支到 `0x200001c4` 時繼續；其他先前出口（包括 `0x200001d8`）不執行。既有 `checked_heap` 經 carrier 身分、複製映射、212-byte heap SHA-256 與 evidence 核對；本階段另有逐指令 ledger，並非接受任意重算 digest 的程式。RAM 到來源 flash 的映射仍是研究假設，不是實機觀測。

| RAM PC | flash PC | bytes | 條件操作 |
|---|---|---|---|
| 200001c4 | 40434 | d623 | qk.c.lhu a3,4(a5) |
| 200001c6 | 40436 | 4e23 | qk.c.lhu a1,4(a4) |
| 200001c8 | 40438 | 1843 | lw a4,0(a4) |
| 200001ca | 4043a | a106 | addi a3,a3,8 |
| 200001cc | 4043c | ae96 | add a3,a3,a1 |
| 200001ce | 4043e | d6a3 | qk.c.sh a3,4(a5) |
| 200001d0 | 40440 | 98c3 | sw a4,0(a5) |
| 200001d2 | 40442 | 7e22 | qk.c.lhu a5,6(a2) |
| 200001d4 | 40444 | a107 | addi a5,a5,8 |
| 200001d6 | 40446 | 7ea2 | qk.c.sh a5,6(a2) |
| 200001d8 | 40448 | b7470240 | lui a5,0x40024 |
| 200001dc | 4044c | 99b7 | j 0x20000122 |

`qk` 操作採用 evidence 的**條件 Xwchc** 解釋；標準解碼器對這五條分別給出 `fld ft7,336(sp)`、`fld ft6,208(sp)`、`fsd fs5,448(sp)`、`fld ft4,472(sp)`、`fsd ft11,256(sp)`，本模型不執行標準浮點語義。其餘是標準 RV32/C。算術與地址 32-bit 回繞，半字載入零擴展、半字儲存截斷；對齊檢查先於後端存取。每條成功後提交 trace 與下一 PC；存取失敗時 PC 指向失敗指令且之前狀態保留，後端自身副作用不回滾。跳轉已執行，停在 `0x20000122`，不執行該處 store 或之後 RET；此前條件分支也已執行。這不是完整 ISA emulator。

測試以既有獨立入口 oracle 延伸手寫完整 32 registers、byte map、trace、events、PC 和寫入期望；普通 byte-map 與 accounting 寫入額外改變 special pointer 的合成 backend alias 分別測試。兩種配置均實際從入口覆蓋 `0x200001c2` 零及非零分支；後者不進入 merge。另有直接 boundary 的 isolated 真正重疊地址測試，不能證明入口可達。每個新記憶體操作測試失敗時已提交狀態，讀取額外測試短／長回傳；後端事件由後端紀錄。逐 byte mutation 時 mock 掉前序驗證，以免前序 digest 掩蓋新 ledger；獨立解碼 jump immediate，並逐列核對 evidence bytes、大小、opcode、來源地址及 Xwchc 標記。

增強測試逐一以手寫預期的 registers、完整 byte map、trace、events、PC 檢驗每個新存取指令的 fault，不再以受測機器的即時快照為 oracle。另以 `a2+6 == a5+4` 建立真正重疊：後續讀取必須看到先前的半字寫入；模擬預取舊值的 mutant 被完整狀態 oracle 拒絕。accounting 初值 `ffff` 時，`1d6` fault 保留 a5=`10007`，成功只寫 `0007`。入口鏈的更早 branch 抵達相同 `1d8` 時不執行新 ledger。另驗證 backend 寫入一 byte 後拋錯：該 byte 不回滾，PC/trace 保留在失敗指令前；這只描述該合成 backend，並非硬體原子性結論。

本目錄執行 `python -m unittest test_heap_release_merge_step` 與 `python -O -m unittest test_heap_release_merge_step`，各 8 tests 通過。所有記憶體、alias 和 fault 為合成情境；不能由此推斷真機指令 profile、記憶體別名、實際可達性或硬體結果。未連設備。
