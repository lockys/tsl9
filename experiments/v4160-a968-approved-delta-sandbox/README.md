# A968 delta sandbox：未完成，fail closed

這只是隔離基線的可測小步，不是核准，也不會產生 candidate。`baseline.py` 把既有 reference 複製到新目錄，固定原 generator、verifier、manifest 與 13 個 data spec，執行未修改 generator 並與原 build manifest 逐 byte 比對。原 verifier 仍檢查完整 origin/curated hash、adaptation、inventory 和 unit。測試使用暫存目錄；不修改其他實驗或 `src`。

尚未實作 immutable baseline 的獨立封存及 modified generator、人工 spec 驅動、完整 candidate 和逐欄 exact 比對；因此 `candidate()` 無條件拒絕。也尚未涵蓋 additional unit、flags 和 marker 的指定錯因。不要把 baseline 通過當成提案可接受或官方建置驗證。

13 個 data-spec pins 僅本地觀測，並非外部核准；`v4160-a968-manifest-delta-spec` 是未核准提案。信任 Python、OS、guard、reference 的其他依賴及無並行修改；固定 hash 不是簽章。未執行韌體或硬體。

```
python -B experiments/v4160-a968-approved-delta-sandbox/test_baseline.py
python -O -B experiments/v4160-a968-approved-delta-sandbox/test_baseline.py
```
