# 機敏資料稽核範圍與結果

[English](privacy-audit.en.md)

本次對 `2f15d25bee22c1c192e2cf9c8bdf545116c29236` 的完整已追蹤內容及最新提交做本機靜態稽核，另掃描本機所有 ref 可到達的39個提交。未向外傳送分析檔案，也未使用任何候選憑證連線服務。

| 範圍 | 實際涵蓋 |
| --- | --- |
| 提交時的完整 HEAD | 3081個檔案；含原 APK、解壓後成員、內嵌 wxapkg 與 BIN；4962個被掃描 payload |
| 該次最新 commit | 96個變更檔案，規則命中0 |
| 本機可到達歷史 | 39個提交、2915個不同 blob，4796個被掃描 payload；所有113個歷史候選均對應到已審查的 HEAD 候選，新增未審查上下文0 |
| 本次 Morphe 匯入 | 63個來源／文件檔案，375285 bytes，規則命中0 |

HEAD的117個初步命中已按實際內容分類：50個裝置ID形狀字串是原始指令／資料的十六進位或明示合成測試值；17個命名secret形狀字串是SDK欄位、型別、驗證策略或API操作名稱；6個MAC形狀字串是placeholder；7個VIN形狀字串是格式／數值常數或DEX編碼巧合。37個email形狀字串來自第三方函式庫中繼資料、維護者聯絡資料、編譯器識別字或vendor SDK常數；未對其外部身分或服務有效性進行驗證。

在此範圍內未發現已確認的Token、API憑證、私鑰，或使用者實際UID／VIN／MAC。輸出僅保留位置、類型與分類，不保存命中值。新提交前會再掃描實際commit，要求新變更命中0，且既有命中全部已分類。

仍有1個Tencent SDK內email樣式常數，其用途與個人身分尚未確認；原APK保留原樣。這項未知與Git作者email均列為殘留，不據此宣稱「完全沒有任何機敏或個人資料」。

**Git歷史仍有作者／提交者email中繼資料，包含兩個非noreply身分；本次未改寫歷史。** 依使用者要求保留現有Git設定；本次目錄整併未建立新提交。原APK中公開散布的SDK識別資料及維護者聯絡字串仍保留，不能把本次結果解讀成儲存庫沒有任何個人資料。

Morphe來源已排除原專案`.git`、附件、APK／BIN、下載工具、建置產物、簽章金鑰、硬體擷取記錄與`local.properties`。私人Drive交付連結及個人主目錄預設值已從匯入副本移除；原本機專案保持不變。[匯入清單](../tsl9-morphe/import-source-inventory.json)

可用[離線稽核程式](../scripts/audit-sensitive-data.py)重跑規則掃描。完整本機收據為`exports/privacy-audit-head-2f15d25.json`、`exports/privacy-audit-history-2f15d25.json`及`exports/privacy-audit-morphe-import-final.json`；它們不隨原始碼上傳。分類與雜湊列入本次本機交付／發佈收據。

規則與人工分類不能證明所有加密、混淆或未符合規則的資料都不含秘密。歷史涵蓋本機ref可到達物件，未檢查遠端已刪除或不可到達物件。沒有APK執行、硬體連線、憑證測試或Git歷史清理。
