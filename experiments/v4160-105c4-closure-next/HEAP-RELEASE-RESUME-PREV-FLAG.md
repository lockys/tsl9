# 離線 resume：previous flag

從已完成 `heap_release_resume_handoff.Machine` 的 unequal/fallthrough 結果交接，在相同 source machine 上繼續；寄存器、記憶體、trace 和 backend events 均不複製。必須真的停在 198、reason 為 fallthrough、trace 末尾為 194，且上游不在執行中；每個上游 wrapper 只可交接一次。這是協作式 API，不防直接竄改公開的 source、trace 或私有標記，也不能阻止直接呼叫舊 source；禁止外界在交接後驅動舊 source 或上游 wrapper。新 wrapper 不允許對 pc、reason、regs、memory、trace 等轉發欄位遮蔽賦值；讀取仍指向 source，列表及 memory 本身仍可變。

條件 Xwchc：198 `ea22` 讀 `(a3+6) mod 2^32` 的對齊半字，little-endian 零擴展到 a0；19a `11e9` 在 a0 非零時跳 1ae，否則到 19c。只 retire 兩條，目的地不執行；budget 每次呼叫按成功 retire 計數，0 可暫停。重新呼叫可續跑，已停目的地不重播。每次執行先校驗完整固定候選 bytes、上游及本段 ledger。

load fault 不退休、不更動暫存器或 PC；backend 自身的 events、記憶體修改和例外不回滾。修復後可重試；錯誤長度或非 bytes 亦拒絕。backend callback 重入此 continuation 或上游 wrapper 會拒絕，guard 在成功及例外後釋放。這不承諾外部 backend 的交易性，也不限制 callback 直接修改共享物件。

標準 ISA 解碼器將 `ea22` 解成 `fld ft5, 152(sp)`，與此候選整數 load 不同；此處不模擬標準浮點解讀。evidence 的安裝映射、實際 Xwchc profile 和目標可達性均未證實，這不是裝置執行證據。

測試使用獨立固定狀態預期，涵蓋兩分支、32 registers、共享 trace/events/memory、所有兩指令 budget 切點、短/長/錯型讀、backend exception 副作用、修復、三種入口各自未捕捉的重入與完整候選逐 byte 變造（每個 byte 僅翻轉最低 bit，非遍歷所有 bit）；舊 isolated prev_flag 僅作額外比較。執行：

```
python -B -m unittest test_heap_release_resume_prev_flag
python -B -O -m unittest test_heap_release_resume_prev_flag
```
