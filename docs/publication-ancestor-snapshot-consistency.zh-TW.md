# 五個共同祖先的完整歷史快照一致性

```sh
python -B scripts/check-publication-ancestor-snapshots.py
python -B -m unittest discover -s tests -p 'test_publication_ancestor_snapshots.py'
```

只讀取 Git 物件，先驗證各候選為 `e3406c69dc76db553eec685f4b9fa2fafa344646` 的祖先；每個候選獨立讀取**自身同一 commit** 的 publication manifest 和 tree，以 entry 的精確路徑查 regular blob，核對實際 SHA-256 與 byte length，不跨提交借用資料。manifest 路徑必須唯一且合法；數量必須恰為 3,080。

| 共同祖先 | 完全一致 | 缺失 | 非 regular | hash 不符 | 長度不符 |
|---|---:|---:|---:|---:|---:|
| `a812ae142ef01df7090bee63a164ef2ddc69a7b9` | 3080 | 0 | 0 | 0 | 0 |
| `59763ac20e09b997945a0a662059e4ff858e72ce` | 3080 | 0 | 0 | 0 | 0 |
| `90fad38a5440478b15f1f84b0e3de2cbf702e10b` | 3080 | 0 | 0 | 0 | 0 |
| `aff3f10bda76ebaf39d57f904663b5d766f567ee` | 3080 | 0 | 0 | 0 | 0 |
| `2f15d25bee22c1c192e2cf9c8bdf545116c29236` | 3080 | 0 | 0 | 0 | 0 |

結論：五者**各自的歷史快照一致**。這不是說五個快照互相完全相同，也不代表當前工作樹、現行 gate、原始發布來源或原機一致。範圍是 manifest 所列項目，不檢查 tree 額外項目。hash 與長度不符的計數可重疊。合成測試檢查缺失、非 regular、hash、長度、重複和非法路徑、錯誤數量、非祖先及跨提交混用。

每 blob 上限 50 MB；Git 讀取錯誤或超限即失敗而非推定不一致。限於本機可讀 Git 物件，非原子觀察，不防並行或惡意修改。只輸出提交與彙總，不輸出 entry 路徑、內容或內容 hash；未 reseal、修改 gate 或接觸硬體。
