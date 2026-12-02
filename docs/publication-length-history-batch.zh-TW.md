# Publication 長度差異：有限歷史批次診斷

```sh
python -B scripts/diagnose-publication-length-history.py
python -B -m unittest discover -s tests -p 'test_publication_length_history.py'
```

唯讀 Git 物件，不讀工作樹內容、不輸出路徑、檔案內容、hash、diff 或 Git 錯誤細節。固定快照 `b68672237cd1fd58ff6509b3b0f34506a55ce38d`，從其 manifest 選出快照內容 SHA-256 相同而長度不同的條目。對每筆僅查同路徑可達歷史（不追 rename、不搜尋其他 refs 或 dangling 物件），逐一讀取歷史 blob，以封存長度篩選；再分別核對候選版本同一提交的 manifest 內同路徑 hash 和長度。這是逐路徑的確切位元組及 SHA-256 驗證，不是以相似檔案推論。上限 600 個祖先提交、每路徑 600 個歷史項目、每 blob 50 MB；錯誤會令整次診斷失敗，不能當作未找到。輸出只顯示彙總；資料庫仍可能含敏感資料，不會被清理。

本次結果：選出 354 筆；354 筆均在限定歷史找到封存長度的候選，各有一個不同候選內容；354 筆均有候選提交的同路徑 manifest hash 與候選內容 SHA-256、長度同時吻合。這證明各自存在歷史一致的舊內容和舊 metadata，而快照 hash 對應新內容、長度仍等於該舊內容長度；不證明哪個提交造成變更或所有中間版本的演變。354 筆候選對快照的差異均不只是 CRLF/LF 正規化（`other_bytes`）；此粗分類不識別具體修改、原因或敏感資料。若一條路徑有多種候選，差異分類可以重疊；本次沒有。

合成測試涵蓋錯誤歷史 hash、其他路徑不可充當候選、當前 hash 不符須排除及換行分類。查詢受本機 Git 可用物件與限制約束，非完整歷史證明；非原子觀察，不防惡意本機或並行修改。未 reseal、未修改 gate、未碰硬體；結果不代表 publication gate 或韌體驗證通過。
