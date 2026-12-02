# Canonical guard — 未完成、永不批准

離線診斷，不是接受 policy；正常入口始終 exit 1。沿用並 hash-pin scoped diagnostic，後者 pin parser 與八個原始 ELF；這些 pin 不是 provenance 的獨立信任根。

非 leaf alloc 比較包含 section 欄位及 bytes；nonleaf relocation 包含 owner、offset、type、addend、target 及 relocation section 的 name、type、**原始** link/info。原始 index 差異如實顯示，不自動忽略。section 重名拒絕。symbol target 依 symbol table、binding、name 計數；空名 local 另按 owner/special section 分組，同一組即使 value 等不同也拒絕。這是保守的診斷規則，不宣稱 ELF 全域符號解析語義。

**真實輸入不滿足名稱唯一性**：四組 six/seven 都有歧義，因此 strict `snapshot` 直接 fail-closed。入口的 diagnostic 模式僅為揭露所有問題及差異而繼續收集，不是接受或豁免：`ambiguities_fail_closed` 列出每個有歧義的 relocation site 和 target。C 的每側有 5 筆，首筆為 `.Lpcrel_hi0` 同表同 binding 有 5 個；C++ 每側 28 筆，首筆為 `.text.tsl9_rebuild_register_mask_19106` 中空名 local 有 3 個。完整原因以入口 JSON 為準。所有四組 nonleaf alloc 診斷相等，但保留原始 link/info 後 nonleaf reloc 均不相等；不可因此推論等價。

`excluded_leaf_not_approved` 明確逐側列出被排除的 leaf 原始 section header/bytes、原始 relocation records 和 relocation section header/bytes（含原始索引）；不是核准。真實資料中 six leaf 有 0 筆、seven leaf 有 4 筆 reloc。global/function symbol 比較不排除 leaf。尚未獨立核實 evidence、審核差異或完成所有 ELF header、section info 等語義；不得據此判斷最終連結或執行行為。

測試對真實 six/seven 比較中 seven 的非 leaf byte 做記憶體 mutation，並逐一變異 nonleaf relocation section 的 name、link、info 和 relocation owner，確認 compare 報差異。八個固定 ELF 的 leaf exclusion 依離線實測結果硬編預期：逐側完整比對 section 與 relocation section header/bytes、全部 relocation records 及精確數量（six 0、seven 4），不以當次輸出作預期。亦測試同名不同 value、空名 local section context 和精確錯因。入口子程序繼承測試程序的 `sys.flags.optimize` 數量，並檢查報告的 `python_optimize` 及 exit 1；正常、`-O` 及 `-OO` 均如此。輸入檔不被修改，沒有執行固件或硬體。

```sh
python -B experiments/v4160-seven-leaf-canonical-guard/guard.py  # exit 1
python -B experiments/v4160-seven-leaf-canonical-guard/test_guard.py
python -O -B experiments/v4160-seven-leaf-canonical-guard/test_guard.py
python -OO -B experiments/v4160-seven-leaf-canonical-guard/test_guard.py
```
