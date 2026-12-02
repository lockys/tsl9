# Candidate release: successor flag branch

離線候選模型；不是 ISA emulator，亦不證明已安裝韌體、實際複製映射或硬體 Xwchc profile。繼承鏈的入口是 release 入口 0x20000110，不是任意 PC；僅當上一階段停在 0x200001c0 時繼續。此前出口不變。測試中以 mock 直接置入 boundary 的案例僅驗證局部語義，不證入口可達。

| RAM PC | 條件映射 source flash PC | bytes | 假設 Xwchc 的操作 |
|---|---|---|---|
| 0x200001c0 | 0x40430 | 7623 | qk.c.lhu a3,6(a4) |
| 0x200001c2 | 0x40432 | 99ea | bnez a3,0x200001d8 |

標準解碼器對 `7623` 的替代解讀是 `fld ft6,344(sp)`；模型選用條件 Xwchc，不模擬標準浮點語義。半字地址按 RV32 加法回繞，要求對齊；讀取小端零擴展至 a3。branch 已執行，PC 是**下一條尚未執行的指令**：非零為 0x200001d8，零為 0x200001c4；兩個目標均未執行。若讀取錯誤、未映射或長度錯誤，PC 保持 0x200001c0，讀取及 branch 均不提交；後端自己的副作用不回滾。

測試包含真入口合成記憶體、全部 32 個 registers、完整 byte map、trace 和事件，獨立寫出的期望基於既有 fixture 的入口鏈期望，非硬體 oracle。原有 `make` 使用人工 backend 寫入 alias：寫 accounting 半字時額外更改 special pointer，並非 CPU 的額外 store，也不代表硬體行為。另有普通 byte-map 案例使用 `make(alias=False)`，初始化 special pointer 為 0x12345678（不同於 0x1008），驗證前一 branch 落入 0x200001c0，並以零與非零半字分別到達兩個目的地；其完整狀態 oracle 從 `fixture.expected(before, alias=False)` 延伸。該 fixture 仍包裝 write，但 alias 關閉，不產生額外寫入。

其他測試涵蓋半字極值、失敗與短/長讀取、未對齊、地址回繞、記憶體 alias、此前分支出口。證據核對 opcode、類型、大小及適用的標準替代等欄位，另由 CB 格式 immediate 位元獨立計算 branch 目的地。局部 ledger 在繼承驗證被 mock 掉時逐 byte mutation 驗證，包括 branch，因此不會由繼承的 identity 檢查掩蓋。原始證據 `experiments/tsl9-resident-heap-core/evidence-v1.json` 不修改。

在本目錄執行 `python -m unittest test_heap_release_coalesce_branch` 和 `python -O -m unittest test_heap_release_coalesce_branch`，各 6 tests 通過。未連設備、未執行目標或使用網路。
