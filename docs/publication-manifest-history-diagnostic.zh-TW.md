# Publication manifest：限定歷史的唯讀診斷

## 重現與界限

在具備完整相關 Git 物件的本機 repository 執行：

```sh
python -B scripts/diagnose-publication-history.py
python -B scripts/verify-runtime-loop-readme-transform.py
python -B -m unittest discover -s tests -p 'test_runtime_loop_readme_transform.py'
```

第一個指令固定讀取 `b68672237cd1fd58ff6509b3b0f34506a55ce38d` 的 Git tree 與其中的 manifest，而非現有工作樹；manifest blob 為 `ed0358069d56c43d04b46485e2feaca5f65ba53b`。先掃全部 3,080 筆，再只對 hash 不符者查該提交可達歷史、同一路徑的 `git log --full-history` 版本；不追 rename、不掃其他 refs 或 dangling objects。上限為 600 個祖先提交、每路徑 600 個歷史項目、每 blob 50,000,000 bytes。使用 Git batch 在記憶體中計算 SHA-256；僅印彙總，不印路徑、blob、差異、敏感值、Git stderr 或例外細節。限制、錯誤及缺失不能當成找不到的證明。Git 物件庫仍可能包含敏感資料，須繼續保護；此操作不清理歷史。輸出是一次非原子觀察，不防惡意本機環境或並行物件庫修改。

## 實測

- 固定快照：2,630 筆 hash 和長度均一致；354 筆 hash 一致、長度不符；96 筆 hash 和長度均不符；無缺失。
- 96 筆中 **96 筆**均在上述同路徑、限定歷史內找到同時符合 manifest SHA-256 和長度的 Git blob；0 筆在此範圍未尋回，0 筆達到限制或遇到歷史讀取錯誤。這表明 pin 對應過真實的歷史內容，而固定快照的現行內容已不同；並不代表目前內容錯誤、應恢復歷史敏感內容，或歷史 blob 適合發布。0 個未尋回僅適用此固定集合及成功完成的本次查詢。
- 96 筆中 1 個同路徑在匿名化提交 `f23f6bd2b943da416e3e595cefe407fe52554505` 有變更；其匿名化提交前後都不是該筆已尋回 pin，不能據此歸因該 96 筆的差異或宣稱 transform 可重建。其餘 95 筆沒有建立該提交同路徑前後均存在且內容變更的證據；不排除該路徑缺失、其他提交或其他形式的匿名化。
- 獨立的 354 筆類別案例：同一匿名化提交中，一個 evidence JSON 的前版本內容與前 manifest 的 hash、長度一致；提交後內容改變，新 manifest hash 等於新內容，但長度仍是舊內容的長度；固定快照內容仍等於提交後內容。這可證明該案例的 metadata 未同步，**不是** 96 筆之一，也不能外推至其餘 353 筆。工具只輸出布林驗證結果，不顯示內容。
- 另一獨立案例：既有 `verify-runtime-loop-readme-transform.py` 實證歷史 seal 的 README 可透過唯一一行的精確替換得到工作樹 README，並核對其餘 byte 和其他 seal 成員；測試 5 項通過。此例驗證的是特定 source seal 的匿名化轉換，**不是** publication manifest 的 96 筆之一，亦不是單一 commit 快照或完整 proof。

根因應分開看：96 筆是歷史 pin 與固定快照不同的內容身分；354 筆是 hash 已一致但長度 metadata 不一致，且僅上述一例有確證的提交級機制。不能把二者簡化為共同的換行、hash 算法或匿名化錯誤，也不能因找到 preimage 而修改或接受 gate。

未 reseal、未改 gate、未 merge、未刷機；不代表原 publication gate、CI、硬體或 firmware 驗證通過。未測當前工作樹或其他遠端狀態。
