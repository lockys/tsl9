# Fresh CODE / DATA 整合檢查（離線）

既有同一隔離樹 `%TEMP%/tsl9-residual-isolated-jmcwxtm0` 內已有原 verifier 產生的新 CODE 500 物件與 8 個 DATA unit 的 32 物件，各自的 receipt 和 artifacts；本次重用而非重新產生。CODE 位於 `build/curated-source/NEW-ISOLATED-RECEIPT-NOT-HISTORICAL/`；DATA 的確切 receipt、命令與 SHA-256 列於本目錄 `receipt.json`。隔離樹為暫存，可能被清理。其建置來歷、範圍及 CODE/DATA 比較細節見同目錄 `README.md` 和 `analysis/residual-audit-isolated-receipt-investigation.md`。

## 原 gate 的指向不相容

未改 pins、歷史 receipts、manifest 或原 verifier。`experiments/tsl9-safe-gap-functions/verify-source-v1.py` 的 `proof()` 從固定的 `K['curation']` 讀 CODE；`source-proof-v1.json` 對該歷史 receipt 固定 SHA-256 `bcce26a727f65bf38f7620fb358bf86b702f7188f5bb1fc80d9fb9a94684b736`。fresh receipt 不符該 pin，不能以檔案替換或符號連結重定向而保留 pin。該 proof 亦要求保留舊 1489 artifact records；隔離路徑令 500 個 dependency files 的雜湊不同。CODE verifier 的 `audit()` 還要求 receipt 的絕對路徑 input keys 與當前根目錄完全相等。

DATA 路徑亦不是參數：proof 從 pinned manifest 每個 `formal_receipts[0]` 取得歷史 receipt 與其旁的 artifacts；上層 `inputs()` 也固定記錄這些檔案。改 manifest 指向 fresh 將違反 manifest hash 和 extension 精確比較，覆蓋歷史檔案則破壞歷史證據與上層保存的 inputs。`integrate-v1.py` 再要求 proof 和 retained result 相等，`build-v65.py` 及 residual verifier 繼續比較已保存的 source proof。因此沒有不改 pins/歷史收據即可將原 aggregate/residual 指向這組 fresh 收據的方法。本次在隔離樹直接執行未改 residual verifier，exit 1：`Owned build and exact unchanged inputs`。不是原 gate 通過。

## 正負測試

執行 `python analysis/residual-data-independent-replay/integration-check.py`：fresh CODE 由原 `audit()` 通過 250 projections；8/8 DATA fresh receipt 經各原 verifier `--replay` 通過；測試在記憶體中篡改 CODE receipt 一個 input hash，原 `audit()` 拒絕；並確認歷史 CODE receipt 符合既有 pin 而 fresh receipt 不符。測試不改任何 receipt 或 artifact。該負測試是 input hash 拒絕，不是 DATA artifact 變造測試。原 residual gate 的上述失敗是另一個實際負向路徑檢查。

## 非繞過後續方案

保留原 gate、所有歷史 pins 和 receipts 不動，另設明確版本化的 fresh provenance gate：以獨立指定且不可覆蓋的 receipt paths 為輸入，原 verifier 對 500 + 32 物件完整 replay；對每個 artifact 做完整 inventory/hash、來源與依賴閉包、DATA independent reader 和 projection；驗證與歷史結果的指定比較，並在執行前後固定 inputs，拒絕缺失、變造、路徑逃逸及混用 build。其結果必須標為新 gate，而非原 gate 通過；原 residual 若要正式支援 fresh，需經審核設計版本化接口及新完整證據鏈，而不是替換 source proof 或跳過驗證。此方案尚未實作，亦不把獨立 replay 冒充 aggregate。

沒有接硬體、執行目標或產生可燒錄映像；不證明 OTA、硬體行為或 firmware readiness。其他既有工作保留。
