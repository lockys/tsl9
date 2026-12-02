# 完整目標與後續工作

完整目標仍是以 C/C++ 重建必要功能及原機執行層，並證明產出的 BIN 可經原藍牙 OTA 寫入原硬體。本輪的資料錨點與讀域證明只處理其中一個靜態依賴；不構成完整韌體、原 C 物件來源、實體硬體或燒錄相容性的證明。

1. 依最新 actual receipt 的每個剩餘 UND，追查原始 materialization、消費端、有限控制入邊及最後使用。前一階段的 actual relocation 顯示 `1056E` 由 `108E0`／`10BC6` 取址，`1059C` 由 `10938`／`10BF8` 取址；它們只能作為後續種子，尚未證為可直接呼叫的函式、回呼或固定大小資料。不能只憑名稱、位址間距或數字常數消除義務。
2. `1AB58` 的證明限目前已捕獲的入邊及表示出的引用。任意動態 caller、別名、IRQ、記憶體副作用與 runtime mutation 仍未排除。舊 RO carrier 的 section-end NOTYPE0 錨點不證明同一原 C 物件；模型沒有替 byte0 配置 section，LOAD／檔案 padding 仍可能涵蓋該間隙。
3. `1A430`／`1A454`／`1A478` 的 setter 必須分列 `17`／`17`／`53`。BF86 limit、BF88 pointer、BF84 counter 的生命週期、alias 與 IRQ ordering 未證，不據 setter 常數捕成固定 34／106-byte 物件。`1AAE8` 的首次 index、別名及影像缺少的 744 bytes 仍未知，不補零或借用其他版本。
4. 三個來源複製視窗的 D 有效／no-wrap 條件、35,160-byte RAM NOBITS 與數值位址均不能證明原機 RAM、stack、Flash、ROM 或 ABI 相容。16 個已知有限分派域不代表所有動態間接呼叫及中斷目標已閉合。
5. 實體 MCU／PCB、BOOT／resident ROM、啟動與中斷契約、記憶體配置、必要功能等價性及原藍牙 OTA 封裝／接受條件，仍須各自對應證據。使用者目前無法讀取晶片印字，不重複索取或把候選型號當定案。

持續保留 strict final-link 的 fatal frontier 與所有硬體／OTA readiness gate。保持離線靜態分析；不執行或模擬 RV32，不連接硬體、不刷寫、不呼叫第三方服務，也不自動上傳後續重建更新。
