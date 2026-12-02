# R27 原生 A0 報文建構 Implementation Plan

原目標保持：C/C++ 重建必要原機執行層，最終產生經原藍牙OTA接受的BIN；未證明前不宣稱可燒錄。上一輪是實際原生來源、獨立測試與交付的progress。本輪處理DND仍需的13160報文下游，不改成僅有host模型的成功標準。

- [x] 讀回R26交付與129個清單檔案，建立精確model-root副本。
- [x] 對13160本體、資料getters及8CFA送出鏈作獨立靜態核對；原UID只看地址與合約，不讀出／公開內容。
- [x] 先寫可編譯的失敗測試，涵蓋76B payload、兩slot互相繼承、ROM OUT partial prefix、auth gate、live pointer與reply mutation、HALT/TRANSFER。
- [x] 新增freestanding report_packet.c/.h，僅依賴標準整數／大小型別及既有flow/scalar型別；typed C buffer和caller-owned scratch不捏造原native SP。
- [x] 將GD的13160流程改為同源adapter；保留135D4既有路徑。更新所有會編譯general_deep.c的verifier與來源guards，避免漏連新模組。
- [x] 新增freestanding dnd_report binder，讓DA的13160本地callee直接進RP，以共用read backend及caller-owned scratch連接；以三物件partial-link與獨立測試證明這段C呼叫鏈，不冒稱startup／完整映像。
- [x] 完成C11/C++17、RV32 freestanding object、獨立反例及相關回歸；明列ROM72/76/96與8CFA/transport等原機未驗證依賴。
- [ ] 備份後更新C:/Users/locky/Documents/projects/re-tsl9；在目的目錄重跑與核對來源／產物，保留舊封存，寫實際交付紀錄。

只允許本機靜態讀取與自製重建程式測試；不執行／模擬原BIN、不連第三方服務、不連實體BLE/CAN/UART/Flash、不刷寫。精確MCU/PCB/ROM及完整Runtime／混合映像策略仍待使用者資料，不猜配置。單一物件或host綠燈不代表linked image、ROM ABI或OTA相容性。

本計畫使用既有REA證據流程、writing-plans/executing-plans與TDD。原生module由另一名獨立worker用原指令與單獨測試審查，避免以既有GD模型作唯一oracle。交付完成狀態另存analysis/round27-delivery.json，封存計畫可保留交付前快照。
