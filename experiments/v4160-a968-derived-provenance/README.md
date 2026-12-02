# A968 衍生來源 provenance 離線 prototype

**未正式整合，不可刷寫。** 本實驗唯一來源證據為原 manifest 所 pin 的 `state-leaf-reads` origin；其 SHA-256 固定為 `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487`。在新輸出目錄快照 origin、curated 原文、manifest、原 verifier 和 ELF reader；僅以受 pin 的完整文字、唯一 marker 和單次 replacement 移除 A968，記錄 before/after 與 derived hash。curated split 由原 curated 副本獨立作相同操作，並要求其原文與 origin 完全相同。原 src 和 manifest 均不改。

使用原 verifier 的 `flags()` 和 `facts()` 對原始、derived、split 個別真實編譯 C11 / C++17，derived 與 split 的 **完整 verifier facts** 必須相等。另以 original 對 derived 檢查恰好移除 14-byte A968 function 和對應 alloc section、唯一新增 A968 undefined；所有剩餘 verifier facts（含選取 alloc section bytes 的 digest、relocations、function facts）精確相同，並明確檢查 B082 的呼叫 relocation。範例完整 facts、物件雜湊與編譯 flags 記於 `run-01/receipt.json`。facts 是 verifier 選定的物件資訊，不是完整 ELF 位元組或整體映像等同。

A968 的獨立純 C 替代是另一個實驗 `experiments/v4160-a968-pic-split/leaf.c`，而不是本次的 derived origin；既有該實驗 README 記錄其 PIC 連結與原位 bytes witness。此處不將它當作新原始逆向證據，也不宣稱本 prototype 證明其執行語義或完成連結。沒有執行韌體、模擬器或硬體；不證明 RAM 所有權、ABI、完整整合或韌體可用性。

## 重播及驗證

從 repository 根目錄執行，需 Python 3、manifest 指定的來源與工具，以及 `prototype.py` 中硬編碼路徑的 Windows Android NDK clang；其他環境須先依本機安裝調整該路徑。以下 `replay-01` 必須尚不存在；每次重跑改用另一個未存在的單一目錄名稱，失敗留下的目錄也不可覆寫：

```sh
python -B experiments/v4160-a968-derived-provenance/prototype.py replay-01
python -B experiments/v4160-a968-derived-provenance/prototype.py --audit replay-01
python -B experiments/v4160-a968-derived-provenance/test_prototype.py
python -B -O experiments/v4160-a968-derived-provenance/test_prototype.py
```

`*.o` 是 gitignored 的本地臨時產物，不隨 repo 發布；不能依賴 `run-01` 有物件或可直接 audit。乾淨環境應如上新建目錄完整 build 後再 audit。audit 必須有全部六個物件；缺少時拒絕並指出 `missing object`，因為無法重算其 hash 與 facts。測試在新暫存目錄 build/audit，僅刪除該次暫存副本的物件來驗證拒絕，不修改既有 run；另涵蓋 marker、derived、目錄重用及其他 function/section/relocation 改動。

receipt 是**可修改的本地一致性紀錄**，不是不可變紀錄或外部認證；audit 不重新編譯，無法證明現存物件實際由記錄的來源、flags 或編譯器產生。須在可信環境直接重跑新 build，才能觀察該次編譯。固定 hash 只提供本地變更偵測，不構成信任根；此 prototype、原 verifier 的 `flags()`/`facts()` 和 ELF parser 均須可信，parser 及其選取的 facts 可能有缺陷或遺漏，非獨立驗證。編譯器、其資源與工作目錄須在運行期間可信且穩定；只記錄 clang 可執行檔雜湊，不認證整套工具鏈或標頭依賴，也不防並行暫時篡改。輸出只用於此範圍的實驗，不是正式 verifier 全量 audit 或來源整合。
