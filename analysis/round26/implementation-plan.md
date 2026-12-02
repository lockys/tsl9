# R26 提示與回報路徑原生化

目標保持為能由原藍牙 OTA 寫入原硬體的 C/C++ BIN。本輪移除免打擾共用核心仍回交 host 實作的兩個本地函式；它們的更深 ROM、MMIO、排程與報文傳送依賴需明示，不能以模型結果宣稱硬體相容。

- [x] 檢查 R25 實際交付與 125 個來源身份，建立精確副本。
- [x] 從固定 V4.1.00 Runtime bytes 核對 9432 提示與 13B5C 回報入口及所需輔助函式；獨立審查各自契約。
- [x] 在獨立 module 測試中新增可編譯的行為失敗案例，記錄 RED；涵蓋 raw32、資料已知遮罩、prefix、HALT/TRANSFER 與延遲回呼。
- [x] 擴充既有 dnd_actions.c/.h；host 透過同一份來源，移除已遷移重複邏輯。MMIO/ROM 必須保留顯式 backend。
- [x] 通過 C11、C++17、相關回歸與 RV32 freestanding 編譯；由另一位審查者檢查來源與反例。
- [ ] 將已核對的程式、備份、來源清單、測試與限制交付至 C:/Users/locky/Documents/projects/re-tsl9，讀回雜湊驗證。

執行邊界：僅本機靜態分析與自行重建程式測試；不執行原 BIN、不連第三方服務、不操作實體裝置或刷寫。MCU/PCB/ROM 身份與映像策略尚未確認，不猜原機型號或 pinmap。原 VA 仍是邏輯身份，實際 linker/callback binding 待證明。

預計修改既有 dnd_actions、general_helpers 與 host bridge；新增獨立測試及 verifier，沿用既有專案架構。編輯以 native apply_patch 完成，舊輪封存保留。最終交付紀錄另存 analysis/round26-delivery.json。
