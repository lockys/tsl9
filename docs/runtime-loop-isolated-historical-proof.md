# Runtime-loop 隔離歷史材料 proof 重跑

這是混合 Git 來源材料的隔離重建與重跑，**不是單一 commit snapshot，也不是當前工作樹 proof**。沒有修改原 seal、現有工作樹檔案或刷機。

在僅授權目前使用者的私有臨時目錄內，以停用 replacement objects、停用 Git optional locks 的 Git 物件讀取方式重建：

- `f23f6bd2b943da416e3e595cefe407fe52554505` 的 runtime-loop model、原 verifier、依賴 header、選定韌體、seal 及其四個非 README 成員。
- `99de4f9d4da22f0cd28e039e0197defebf48fb72` 的 README blob `120f840654062d21bad5246a6d736f01f4089cef`。它與 seal 指定的長度及 SHA-256 一致；原固定 commit 的 README 仍然不符。

執行前獨立核對原 seal SHA-256 及全部五個成員長度與 SHA-256。指定臨時 proof root、臨時韌體及已安裝 Python，原樣執行封存的 `verify.ps1`，分別以 C 和 `-Cpp` 模式通過：各 6 組、1431 checks。verifier 的 source replay 亦通過其 220 bytes、80 instructions、45 個原始運算元突變拒絕的檢查。沒有修改 verifier 或移除 seal。

負測只修改臨時副本：README 及 contract 各追加一 byte，均在成員長度 gate 被拒；韌體改動一 byte，於輸入 hash gate 被拒。每項測後還原。臨時樹（包括 verifier 產生的 receipt 和 build）已刪除，並確認不存在；未將含本機絕對路徑的 receipt 寫入 repo。

首次嘗試因 PowerShell 自動選到不可用的 Python 而在 proof 重播前失敗；明確指定可用 Python 後，以上兩個完整 verifier 運行才通過。此結果不改變既有歷史單一 commit seal 核對的失敗，也不證明當前 tree、原始 C ABI、目標執行、實體硬體或 OTA／刷機安全；未連網、未操作硬體。
