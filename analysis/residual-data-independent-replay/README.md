# Residual DATA source proof：隔離獨立重播

離線在既有隔離樹 `%TEMP%/tsl9-residual-isolated-jmcwxtm0`，以 exact manifest SHA-256 `9a236345dc8618eac74f3d0ed884294d71e1b37b6dead078dafe1bc447d30689`，使用 NDK 27.1.12297006 的 Windows LLVM。隔離樹的建立及 CODE 重播背景見 `analysis/residual-audit-isolated-receipt-investigation.md`；本次各 DATA verifier 自行執行原有工具、輸入、韌體參考與 header 等 pin 檢查，沒有放寬 hash 或改寫 verifier。

對 manifest 中八個 DATA unit，各自呼叫其原 verifier `--include-curated --trial independent-data-e7c7f370102c4d678f5ce319f3bf70dc`，建立新的 owned build 與 measurement，再以同一原 verifier `--replay` 新 receipt。8/8 build 和 replay 成功：每個 unit 的 C/C++、origin/curated 共 32 個物件、16 組 projection。每個新結果及 portable dependencies 均等於歷史 receipt；32/32 新 `unit.o` 的完整 SHA-256 也等於歷史對應物件。另對每個新物件及相應舊物件運行 aggregate proof 使用的原 independent-readers `audit`，結果均相等。原 verifier 自身執行 static audit、object audit、dependency closure、complete projection 和其 pin 檢查；完整細節依各 verifier 原始碼而定。

`receipt.json` 是本次獨立執行的彙總，不是原 seal 或原 aggregate receipt；其 SHA-256 為 `afc7e84c67cb0ec23e15b50db08ceb062b9b178e8ce6fa69f8d1713836005371`。`runner.py` 記錄執行方法；新 measurement、物件與 log 位於該隔離樹各 verifier 的 `build/<trial>`，彙總 receipt 保留其路徑、命令、輸出及新舊 receipt hash。隔離樹屬暫存，可能被系統清理。

**界限：** 這是 32 DATA objects 的新建及原 verifier replay，加上與歷史結果的比較，並非原 aggregate `proof()` 原封不動通過：它仍綁定歷史 CODE receipt/absolute paths 及先前 artifact records。未聲稱原 residual gate、原 seal 或 full audit 通過。CODE 獨立重播的界限另見上述既有調查；未改歷史 receipt、未改工作樹既有檔案、未接硬體或執行目標、未產出可燒錄 BIN。這不證明硬體行為、OTA、安全性或 firmware readiness。
