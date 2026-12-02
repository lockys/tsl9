# A968 generator delta — 未完成的 fail-closed 小步

**尚未產生 candidate manifest，也未完成 A968/PIC 整合。** 本目錄保存 generator 與 verifier 的副本；測試將它們放進全新臨時 source-path 副本，呼叫真正的 generator。原 `src`、scripts 和先前實驗均不修改。

本步只在 verifier 副本的 `metadata()` 增加原 manifest 和 provenance receipt 的既有固定 SHA-256，並在比對 pin 前拒絕任意層級的重複 JSON key；原逐 record、inventory、unit 及 parser guards 沒有移除。原 manifest 未修改，因此所有普通 record 仍由原邏輯逐條檢查。測試確認 baseline 正常產生 173 files / 125 units / 13 data units 的 manifest，並透過實際 generator 拒絕 manifest、receipt、重複 key、普通 origin/curated 的變異。原 draft 的精確 derived 與 PIC leaf 加入後，generator 仍以 `Complete curated C/C++ inventory` 拒絕，且無輸出。

```sh
python -B experiments/v4160-a968-generator-delta/test_delta.py
python -O -B experiments/v4160-a968-generator-delta/test_delta.py
```

測試依賴 sandbox-2 的 prepare、source-path tree 和既有 provenance receipt；測試時只複製 receipt，verifier 副本再驗證其固定 hash。沒有新增 PIC profile、沒有 derived 特例、沒有 candidate exact delta 或其外部核准，因此目前不能接受 candidate；本步不聲稱完成所請求的 generator delta。要繼續須設計並審核外部固定的完整 delta，保留原 curated 的逐 record 證據，再實作受限 A968 特例和僅用於 PIC leaf 的 profile，並對 replacement、全部普通 guards 與新 manifest 補齊負測。原 generator 的 data spec 仍未獨立 pin；本步不聲稱資料規格已獲核准。固定 hash 不是簽章，也不防範執行期間的並行篡改。沒有執行目標程式、韌體或硬體。
