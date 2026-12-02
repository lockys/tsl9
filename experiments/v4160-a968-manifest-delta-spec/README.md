# A968 manifest delta：嚴格提案，未授權

`proposal.json` 是人工提出的完整新增／替換值，**不是 generator 輸出或批准**。兩份 candidate 的所有其他值必須與固定原始 source manifest / build manifest 相同：物件 key 集合與值及 JSON 類型嚴格相同，陣列順序嚴格相同；物件 key 排序及空白不重要。拒絕任何層級重複 key 或非有限數。唯一新增的非原 source record 欄位為該替換 record 的 `derived_provenance`；其中原始 record 完整保留，並記錄唯一精確 replacement、邊界、固定 receipt。原始 unit 不變。leaf record / unit 依原項之後插入，獨立 `a968-pic-only` profile 僅給 leaf；其 C/C++ flags 為本提案明列序列，原 profile 加末尾 `-fpic`。build manifest 僅變更原 file hash、相鄰插入 leaf file/unit、增加該 profile；其餘 records、profiles、data、window、opaque 原樣。這不是聲稱 generator 支援此格式或完整純 C。

`validate.py SOURCE_CANDIDATE BUILD_CANDIDATE` 唯讀檢驗，不執行 generator，不使用 candidate output/hash 當批准。它固定提案 bytes、原 manifest、build manifest、receipt、來源與 13 spec；驗證 exact replacement 及 derived/leaf snapshot。13 spec pin **僅本地觀測，沒有獨立外部核准**；整個提案亦未被授權。成功僅表示符合此未授權提案，不表示證據、產生器整合或可刷寫已獲批准。

```
python -B experiments/v4160-a968-manifest-delta-spec/test_model.py
python -O -B experiments/v4160-a968-manifest-delta-spec/test_model.py
python -B experiments/v4160-a968-manifest-delta-spec/test_generator.py
python -O -B experiments/v4160-a968-manifest-delta-spec/test_generator.py
python -B experiments/v4160-a968-manifest-delta-spec/validate.py SOURCE_CANDIDATE BUILD_CANDIDATE
```

model 測試涵蓋普通及新欄位 duplicate key、多 leaf、profile 遺漏、flags/順序、全域修改、額外 metadata、型別、原始 record 和非有限數，精確比對完整錯因。generator 對照複用 `v4160-a968-data-spec-baseline/guard.py` 的隔離 snapshot 路徑及 pins，先驗證 guard、正式 verifier/generator、manifest 與 13 specs pins，再在臨時副本執行真 generator：基線輸出逐 byte 相同；原 origin 加 derived destination、leaf 與 proposal manifest 的 generator 以 exact adaptations 拒絕且無 candidate；改指 derived origin 的非提案對照因 inventory 拒絕，重複 destination 對照因 unique paths 拒絕；正式 flags 函數不實作提案 PIC profile。這些副本不修改其他實驗，snapshot 其他依賴仍受信任；pins 為本地漂移檢測而非外部批准。未執行韌體或硬體。信任本程式、Python、OS 及無並行修改；固定 hash 不防共同修改程式和 pins，也不是簽章。獨立審核和授權後才可考慮實作 generator、驗證實際 candidate；目前並無可接受的正式 candidate。
