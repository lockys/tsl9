# 尚未閉合項目

目標維持 active；本輪分類為 progress。已取得原 bytes 或某函式的完整包絡，只能作為後續語意追查的起點。

1. 從 mode event helper 的實際引數追進 `E0AA`，從共享觀察／回報副作用追進 `1651A`。對照讀寫狀態、callback 的來源與取消條件，判定哪些路徑確實影響免打擾。不要把整個混合 dispatcher 的所有其他功能都稱作已閉合，也不要在實際 in-BIN 函式前沿改標成 ROM 未知。
2. `B5BA/BC1A` 完整包絡仍包含共享功能。逐條對照 [call-frontier.json](call-frontier.json) 的 callsite 與 [Consumer 呼叫帳](consumers/call-ledger.json)，為相關分支建立狀態依賴；與 R19 先前重建的 helper 合併時仍須核對固定原 bytes。
3. 設定更新目前保留精確 copy window；若要聲稱 G5 完整，須核對相關 dispatcher 的 admission、來源長度、回報與 reset/cancel 互動。精確 gp census 與有限直線 store locator 都不能代替完整 alias 證明。
4. 對已知 callback 與表項保留註冊、寫入、使用及取消的來源證據；對任意 RAM 值與 ROM／DMA／硬體寫入保留未知。`9102` 的 mode byte、opaque argument 與 ROM 計時器路徑必須分開，避免重新引入「一定週期執行」的推論。
5. 完成以上後，再逐項審查 [原始要求](goal-requirements.json) 和 [本輪審查](goal-audit.json)。C/C++ 免打擾實作、原始碼完整還原與實機物理效果是另外的結果，不能由靜態解碼或 host model 通過推得。

後續仍限本機靜態分析；沒有自動 API 測試、原韌體執行／模擬、BLE／CAN 操作或燒錄計畫。後續成果繼續交付至使用者指定的 `C:\Users\locky\Documents\projects\re-tsl9`。
