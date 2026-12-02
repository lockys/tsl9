# A968 scoped manifest：格式研究，fail closed

**沒有實作可授權的 scoped guard，也沒有可接受的 candidate。** 依任務的缺乏可靠 candidate 時之 fallback，只研究格式及測試，不修改 generator、原 guards、`src` 或既有 run。`research.py` 僅以人工提案構造記憶體內模型、讀取已存在檔案比較，永遠非零退出；不輸出 candidate、不批准、不驗證全部 ordinary guards 或 artifacts。模型的正向測試只是合成資料，不是 candidate 證據。

## 唯讀調查結果

- `v4160-a968-manifest-delta-spec` 的提案及 13 data spec 本地 pins 並無獨立外部批准；其 generator 對照顯示原 generator 拒絕 proposed inventory，無 candidate 輸出。
- `v4160-a968-full-baseline-proof` 曾 fresh compile/static audit 500 jobs，但本身 fail closed：13 spec 無獨立歷史 bytes 憑證，並非完整依賴信任根，receipt 非外部證據，且比較的並非完整 ELF 身分。
- 當時唯讀枚舉 `experiments/v4160-a968*/**/src/source-manifest.json` 得 25 個、各有同目錄 build manifest；25 個 source bytes 均等於 SHA-256 `30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479` 的原 baseline。25 對均不符合提案模型。此搜尋範圍有限，不聲稱其他位置不存在檔案。
- 例如實際 `v4160-a968-pic-aggregate/run-01/tree/src/` 的 source 是上述 baseline，build SHA-256 為 `5768e8570541586d2702b3ddb746a718f9a1027847b32ae51842d981be1db5c8`；兩者均不符合模型。原固定 build SHA-256 是 `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`。不能把不同的 build 或即時計算 hash 當批准。

下一步須先取得明確外部授權、獨立且可追溯的完整 bytes 與依賴歷史憑證，以及實際已存在的 source/build candidate；再設計獨立消費者，核對精確 delta、唯一性、全部原 guards 和真實 artifacts，並以有效 candidate 作負例基底。不能根據本地提案猜測授權 policy。

## 重播

```
python -B experiments/v4160-a968-scoped-manifest-proof/research.py --scan
python -B experiments/v4160-a968-scoped-manifest-proof/test_research.py
python -O -B experiments/v4160-a968-scoped-manifest-proof/test_research.py
python -B experiments/v4160-a968-scoped-manifest-proof/research.py experiments/v4160-a968-pic-aggregate/run-01/tree/src/source-manifest.json experiments/v4160-a968-pic-aggregate/run-01/tree/src/source-build-manifest.json
python -O -B experiments/v4160-a968-scoped-manifest-proof/research.py experiments/v4160-a968-pic-aggregate/run-01/tree/src/source-manifest.json experiments/v4160-a968-pic-aggregate/run-01/tree/src/source-build-manifest.json
```

掃描及後兩條比較命令均預期 exit 1；測試也明確檢查正常比較、缺檔、無效 JSON、pin mismatch 和自訂 usage 錯誤的 exit 1，並在直接比較和掃描的 `main()` 執行期間注入 `RuntimeError`，確認 exit 1、保留 traceback 且不誤報匹配或普通比較錯誤；注入 `TypeError` 則確認現行 `__main__` 寬捕捉使其 exit 1、stderr 顯示 FAIL CLOSED，不要求 traceback，也不輸出匹配結果（本 CLI 不使用 argparse）。`--scan` 測試區分無效 source、無效 build 與有效但不符合模型的檔案。`--scan` 按路徑排序列出受限 glob 的 source candidates、數量及同目錄 build 的比較或讀取／嚴格 JSON 錯誤；數量與結果會隨檔案增減改變，並不涵蓋 glob 外的檔案或單獨存在的 build。掃描不建立或修改 candidate，匹配也不是批准。格式比較保留物件完整 keys、JSON 類型及陣列順序；物件 key 順序不計，拒絕 duplicate keys 和非有限數。測試對固定真 baseline 檢查 SHA pin 與 baseline mismatch；對從真 baseline 和既有提案構造的**未授權合成模型**變異普通欄位、額外 record、順序、重複 unit、普通 build 欄位、duplicate JSON key、非有限數與型別。它們不是有效 candidate 的 negative mutation，也不能替代原 guards 測試。pin 是漂移檢測而非簽章；信任程式、Python、OS 和無並行修改。沒有執行目標韌體或硬體。
