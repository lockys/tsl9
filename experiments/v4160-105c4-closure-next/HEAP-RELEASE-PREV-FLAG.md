# Isolated previous flag branch

離線候選模型；入口 `0x20000198` 的暫存器及記憶體均由呼叫者合成。可由前一 isolated 模型的 unequal 結果銜接，但這不是目前有界實際入口可達性、安裝映射、晶片 ISA 或硬體行為的證明。

| PC | flash PC | bytes | 條件候選解讀 |
|---|---|---|---|
| 20000198 | 403c8 | ea22 | Xwchc `qk.c.lhu a0, 6(a3)` |
| 2000019a | 403ca | 11e9 | `c.bnez a0, 0x200001ae` |

原 evidence 的標準 decoder 對 `ea22` 給出 `fld ft5, 152(sp)`，不是這個整數載入；本模型只採條件 Xwchc 解讀，不模擬標準浮點路徑。先計算 `(a3+6) mod 2^32`，檢查半字對齊，讀兩個 little-endian bytes，零擴展寫入 a0；隨後比較完整 a0 是否非零，非零停在 `0x200001ae`，零停在 `0x2000019c`，均包含分支 trace，目的地不執行。兩指令無移位；地址加法的 RV32 回繞與半字零擴展不應誤作有號值。無模型寫入，a3 等其他寄存器不變；記憶體可與任何合成指標值 alias，但載入不修改它。

失敗在 load 時 PC 留在 198，trace 不包含該指令，寄存器不變；未對齊不呼叫 backend，短或長讀亦報錯。backend 在回傳錯誤或錯誤長度之前的自身副作用不回滾。事件順序是一個二位元組 read，之後 branch 不訪存；這是合成 memory 契約而非硬體例外規範。

測試以 evidence 與獨立固定預期檢查全暫存器、PC、trace、事件、記憶體、零/高位/回繞、fault 與前一 isolated 模型銜接；對 executor 產生有效的地址、端序、條件、目的地、trace 變造並要求同一獨立 oracle 拒絕。ledger 逐指令變造獨立繞過上游驗證，並非單靠摘要拒絕。從此目錄執行：`python -B -m unittest test_heap_release_prev_flag` 及 `python -B -O -m unittest test_heap_release_prev_flag`。
