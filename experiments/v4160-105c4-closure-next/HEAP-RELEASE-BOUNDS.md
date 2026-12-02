# 離線 release bounds 分支與 tail

以 `heap_release_nonzero_prefix.Machine` 為前綴；輸入須為 immutable `bytes`，沿用完整 212-byte heap SHA-256 與獨立指令 ledger，另固定本分支、tail、restore、RET 與 fallthrough 讀取的 bytes。`entry.checked_heap` 透過 bridge 核對參考載體、條件複製映射及 evidence。不得將重算 hash 當作指令驗證的替代。

`evidence-v1.json` 記錄 `0x2000013c: 63fe6708` 為 `bleu t1,a5,0x200001d8`，以 RV32 無號比較 `t1 <= a5`。不成立停在 `0x20000140`，不執行 `lw a7,0(a5)`。成立執行 `0x200001d8` 的 `lui a5,0x40024`，`0x200001dc` 的跳轉至 `0x20000122`，再以 `sw a6,524(a5)` 恢復合成記憶體，停在 `0x20000126` RET **之前**。trace 僅包含成功執行的指令；故障時 PC 指向失敗指令，之前狀態不回滾。記憶體和故障由呼叫者提供；讀取回傳必須是指定長度的 bytes，模型會檢查。原子 word 寫入、失敗時不部分寫入是記憶體實作的假設，模型無法保證自訂實作遵守；測試僅注入寫入前的失敗。允許合成 alias；不假定這些位址在真機可別名或具有特定硬體意義。

這是參考映像的有界手寫主機模型，非真機執行、非完整 ISA 模擬、非安裝映射或啟動證明；不執行其他路徑、不接設備。

在此目錄執行 `python -m unittest test_heap_release_bounds` 與 `python -O -m unittest test_heap_release_bounds`。
