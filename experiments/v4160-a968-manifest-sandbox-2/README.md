# A968 manifest sandbox 2 — wrapper draft，未完成

**沒有整合成功，不可刷寫。** 正式 generator 固定 173 files、125 units，呼叫原 `metadata()`，沒有 PIC profile 擴展介面；`flags()` 對未知 profile 不加 `-fpic`。本草稿不修改它們、不自核准即時 hash，也不把預期拒絕當成整合成功。

## 重播

在工作區根目錄：

```
python -B experiments/v4160-a968-manifest-sandbox-2/draft.py
python -B experiments/v4160-a968-manifest-sandbox-2/test_draft.py
python -O -B experiments/v4160-a968-manifest-sandbox-2/test_draft.py
```

`draft.py` 在全新臨時副本先跑真實 generator；再將精確 derived 及 pin 的純 C PIC leaf 放入副本並再次呼叫同一 generator。實測 baseline exit 0，candidate exit 1（`ValueError: Complete curated C/C++ inventory`），沒有 candidate manifest；wrapper 故意以 exit 2 結束，代表未完成。這並不是生成新版 manifest，也沒有 approved delta。baseline 讀取實際輸出並完整解析，比對摘要 hash、173 records、125 units、13 data units、manifest 欄位與 profiles。測試檢查真實 generator 的 exit 1、最後完整 ValueError 訊息及無輸出，涵蓋 curated/original 來源、recorded adaptation、manifest 和重複 destination alias；另在隔離副本逐一變異固定 input pins，並檢查未知 PIC profile 的 flags。`-O` 也傳給 generator。臨時副本自動清除，不改 `src` 或既有實驗。

來源依賴先前 source-path tree；完整 src 副本與目前 src 的路徑/hash 比較，generator、verifier、原 manifest、derive 程式和 leaf 有外部既有固定 hash；derived hash 使用 build-contract 既有 pin。baseline 原始來源及其 hash evidence 保留在原 manifest 和既有 build-contract/provenance，沒有覆蓋。data spec 取目前工作樹，未獨立固定；比較不提供簽章或並行修改防護。generator 本身不驗 data spec hash，因此其 baseline 成功不證明這些 spec 被外部核准。

另外曾實跑 `python -B experiments/v4160-a968-build-contract/check.py`，C/C++ 單 unit origin/curated、derived 和 PIC facts 通過；這是在原樹執行，不是本副本完整 audit，不是整合驗證。

## 尚未完成

必須先設計可保留原 origin/curated 完整驗證及原 hash evidence 的受控 derived schema，為 PIC 定義明確 profile，更新 generator inventory，取得外部審核固定的完整 exact manifest delta（不能用這次輸出自行核准），重新生成後比對全部 ordinary records，重編及 audit 所有 unit、aggregate、alias/unresolved，並以獨立變異測試驗證。現階段沒有這些結果，亦未在此副本執行完整 250 次編譯比較。沒有執行韌體、模擬器或硬體，沒有提交或推送。
