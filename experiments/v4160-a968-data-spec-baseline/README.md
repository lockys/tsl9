# A968 data spec baseline（唯讀、未外部核准）

本實驗只建立**本地觀測 pin**，不是獨立批准。`local-observed-pins.json` 的 13 個 SHA-256 是本次從目前工作樹計算；`guard.py` 的固定 hash 僅用來偵測其後改動，不能把兩者視為既有憑證、簽章或審核。要取得完整 spec 獨立 pin，仍需先前可信、不可變且涵蓋原始完整 spec bytes 的憑證，或經獨立審核的新外部基線。

## 來源核對與範圍

- `experiments/v4160-a968-manifest-sandbox-2/draft.py` 已固定 source manifest、generator、curation verifier；該實驗 README 明言當時 spec 是即時工作樹，未獨立固定。`experiments/v4160-a968-expected-delta-proposal/open.json` 亦記錄此缺口。
- `experiments/v4160-a968-extern-witness/run-01/input-sha256.json`、`guard-checks.json` 及既有 `scripts/audit-explicit-carriers.py` 記錄固定 build manifest SHA-256 `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`。固定 manifest 能獨立限制生成後的 data unit、flags profile、window 和 opaque，**不包含完整 spec**，不能推導其他 spec 欄位的獨立核准。
- 在上述 extern-witness、full-integration、pinned-build、build-contract、manifest-sandbox-2 的 receipt/guard trees 對 13 個目前 spec 原始 SHA-256 搜尋無命中；另 `git grep` tracked 檔無命中。這不是對所有歷史、未追蹤資料或外部憑證的窮盡證明；目前未找到完整獨立 spec 憑證。
- `src/source-manifest.json` 的固定 bytes 決定 13 筆 spec 路徑、順序及來源 unit；固定 verifier 在隔離 snapshot 中檢查原始來源及 curated files 的既有 hash/適配。實際 spec 僅取目前工作樹的這 13 個，不取舊 snapshot；其他 generator 來源及 curated files 使用舊 snapshot，而非目前工作樹。generator 讀這 13 個實際 spec，完整生成結果逐 byte 比較固定 `src/source-build-manifest.json`；這只驗證該組輸出與舊 snapshot 的來源，不證明目前工作樹其他 source 或 inventory。data units、profiles 的 flags、window、opaque 另明確檢查。

## 執行

```
python -B experiments/v4160-a968-data-spec-baseline/guard.py
python -O -B experiments/v4160-a968-data-spec-baseline/guard.py
python -B experiments/v4160-a968-data-spec-baseline/test_guard.py
python -O -B experiments/v4160-a968-data-spec-baseline/test_guard.py
```

guard 對 spec 執行嚴格 JSON 重複 key / 非有限數拒絕、flags schema 類型檢查和原始 bytes 固定；這不是完整 schema 認證：完整欄位、型別、值及順序均受本地觀測 pin 約束，不從即時內容自動更新批准。固定 manifest 和輸出也驗唯一 keys、固定原始 bytes；比較為 fail-closed。測試涵蓋 duplicate、非有限數、欄位增刪、型別、順序、flags、固定來源 pins、data units/profiles/window/opaque、完整輸出差異，檢查精確錯因；test-only 模擬 pin 不更改 guard 的 pin。

只向系統暫存目錄寫隔離 snapshot / generator output，結束刪除；不修改其他實驗或 `src`，不執行韌體或硬體。此設計不防同時修改 guard 和 pin、執行期間競態、快照外來源變化，或不可信的 Python / OS；成功不是 candidate delta 核准，不意味可刷寫。
