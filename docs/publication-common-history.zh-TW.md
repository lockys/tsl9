# 單一共同歷史 manifest 候選的唯讀診斷

```sh
python -B scripts/diagnose-publication-common-history.py
python -B -m unittest discover -s tests -p 'test_publication_common_history.py'
```

固定快照 `b68672237cd1fd58ff6509b3b0f34506a55ce38d`；選擇匿名化提交 `f23f6bd2b943da416e3e595cefe407fe52554505` 的父提交 `e3406c69dc76db553eec685f4b9fa2fafa344646`，作為**單一**共同歷史候選，而非逐路徑混合不同提交。先驗證候選為快照祖先，僅讀取兩個提交的 Git tree 與 manifest，不讀工作樹內容、不輸出檔案路徑、內容、內容 hash 或 diff。此候選是有明確提交 provenance 的假設，並非已證實的原始發布快照。

固定快照 manifest 共 3,080 項；選出快照實際 blob 的 SHA-256 與 manifest 相同、長度不同的 354 項。逐項在**同一候選提交**查同路徑的 manifest entry 和實際 regular blob，核對 SHA-256、長度，以及歷史長度等於固定快照 manifest 中的長度：**354/354 均符合**。這比逐條歷史搜尋更強：存在一個共同提交同時承載全部 354 個歷史實際內容及一致的對應 metadata；不證明這是唯一候選、原始發布來源或每項的變更原因。

再對該候選 manifest 的**全部** 3,080 項核對其同提交實際 blob：2,988 項長度及 SHA-256 完全吻合，92 項不吻合，缺失或非 regular 項為 0。因此不能僅憑此候選 manifest 恢復或驗證完整原歷史發布快照；可以識別並讀取該 Git commit 的 tree，但 tree 不等於已證明的原始發布快照，也不能以 354 項結果蓋過其他 92 項。無法排除其他未調查候選或外部封存。

合成負測涵蓋錯誤 hash、缺失 entry、缺失 blob、長度不符、重複 entry、非祖先，以及不能借用後來提交的 manifest。上限每 blob 50 MB；Git 錯誤或無法完整讀取時失敗，不視為負結果。結果限於本機 Git 可用物件，非原子觀察，不防並行或惡意本機修改。沒有 reseal、修改 gate 或接觸硬體；不代表 gate 或韌體驗證通過。歷史物件可能含敏感資料，本診斷不清理或展示它們。
