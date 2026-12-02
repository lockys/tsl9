# e3406 的 92 項不符：同路徑祖先追查

```sh
python -B scripts/diagnose-publication-mismatch-ancestors.py
python -B -m unittest discover -s tests -p 'test_publication_mismatch_ancestors.py'
```

以 `e3406c69dc76db553eec685f4b9fa2fafa344646` 自身 manifest 對其同路徑 regular blob 的長度及 SHA-256 不符項為集合，確認共 92 項。遍歷該提交可達的所有 51 個提交（含自身），在每個提交的完整 tree 查同一路徑，不跟隨 rename；只有 blob 的實際長度 **及** SHA-256 均等於 e3406 manifest 才算匹配。不讀工作樹，不輸出路徑、內容或 blob hash。

92/92 各自在有界祖先內找到，0 未找到。更強的是，以下五個單一提交各自同時含有全部 92 個精確匹配，且其自身 manifest 在這 92 個路徑也均記載相同長度和 hash：

- `a812ae142ef01df7090bee63a164ef2ddc69a7b9`
- `59763ac20e09b997945a0a662059e4ff858e72ce`
- `90fad38a5440478b15f1f84b0e3de2cbf702e10b`
- `aff3f10bda76ebaf39d57f904663b5d766f567ee`
- `2f15d25bee22c1c192e2cf9c8bdf545116c29236`

每個祖先 tree 的匹配數分布：0:4、61:1、75:1、78:2、79:1、80:1、82:1、83:3、84:3、87:23、88:6、92:5。這是提交數，不是不同 blob 數。以上 provenance 是可達提交、同路徑內容與當時 manifest 的證據，不證明原始發布來源、修改原因，也不證明五個提交的其他 manifest 項全部一致；不能將不同提交的證據混成完整發布快照。

限制為最多 600 個可達提交、每 blob 50 MB；超限或讀取錯誤直接失敗，不能推論不存在。僅涵蓋本機可用 Git 物件，不跟隨其他路徑或外部封存，也不防並行或惡意修改。合成負測涵蓋不同路徑、僅 hash 或長度相符、無共同提交、數量與歷史上限；不輸出敏感資料。不 reseal、不 merge、不接觸硬體，不代表現行 gate 通過。
