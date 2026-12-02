# A968 candidate materialization — 保守 fallback，未批准

此目錄只建立記憶體中的 proposed manifest 模型，不輸出 candidate，不批准、不執行 generator 或 verifier。`model.py` 成功建模時仍回報 `passed: false`、exit 1（包括 `-O`）。這不是 requested generator/verifier 證明，也不是 candidate 原 generator 的精確拒絕原因；兩者均未測試。

## 理由與範圍

既有 `approved-delta-sandbox/baseline.py` 從舊 reference tree 複製四個目錄，但只 pin 部分腳本與 manifest，其他依賴、目錄遍歷的 race 和 OS 隔離均未建立獨立可信完整性。僅靠該複製流程不能證明 full tree 安全隔離；依要求採保守 fallback，沒有進入 generator。既有 `scoped-manifest-proof/research.py` 則只作語義模型比較，不是普通 guard 或 artifacts 的證據。

`model.py` 固定原 source/build 原始 bytes 及未批准 proposal 的 SHA-256，記憶體內替換一個 record、各插入一個 leaf record/unit 及一個 build profile。內部 guard 反向移除精確的指定 delta，與兩份原始 manifest 的**完整解析結果**逐項、型別、陣列及物件 key 順序比較，不只比較自己計算的 hash。JSON 重複 key、非有限數和型別不符拒絕。這是結構與值比較，不證明 JSON 原始空白或 individual record 序列化 bytes 被保留；也不證明 record 所指檔案 bytes 符合 hash。未物化任何 manifest，因此不聲稱 bytes 保留的實際 candidate。

本地 pin、proposal、模型及 guard 皆可被同一工作區作者修改，不是獨立批准或簽章。proposal 的 receipt 和 hash 不能獨立證明 provenance，也不能作為 candidate 自我認證；其他依賴歷史未驗證。信任 Python、程式、OS、讀取來源與無並行修改；無 OS 層 sandbox 或 TOCTOU 保證。沒有執行韌體或硬體，不修改原腳本、src 或舊 run。

## 測試

```
python -B experiments/v4160-a968-candidate-materialization/test_model.py
python -O -B experiments/v4160-a968-candidate-materialization/test_model.py
python -B experiments/v4160-a968-candidate-materialization/model.py
python -O -B experiments/v4160-a968-candidate-materialization/model.py
```

測試保留全部 ordinary file/unit 的單項刪除，另對 source 與 build 各個非指定 delta 的 ordinary record，在深拷貝中原索引修改一個現有字串 scalar，不增減索引；目前每筆都有可修改的字串，無需新增 field。逐筆精確驗證相應的 source 或 build baseline exact comparison 拒絕，並涵蓋指定索引前後。另測重排序、重複插入、缺漏、額外 key、profile 更改、重複 JSON key、NaN、溢位及無效 JSON。這不是所有可能 mutation 的窮舉，也不是 original guard 的負例證據。最後兩條命令預期 exit 1。
