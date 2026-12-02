# 八 leaf 離線審計：未完成，拒絕批准

`audit.py` 先核對本機目前審查的 `guard.py` 和直接依賴 `scoped-delta/diagnose.py` SHA-256（固定值在程式內），未通過不啟動子程序。子程序執行已核對的 guard bytes；scoped 由 guard 本身再次核對後執行。這些是本機 pin，不是歷史信任根或八 leaf 輸入的批准。不可抵禦本機並行攻擊者修改依賴；下游依賴由原 diagnostic 的 pin 檢查。

只接受 exit 1、嚴格 JSON 與預期 incomplete schema、四案例和相同最佳化模式。驗證 delta 多重集計數與兩側共享數一致，record 依 producer 序列化 identity 在每側唯一且兩側互斥，並重新檢查 equal；section bytes 長度必須符合 size（NOBITS 為 null），excluded 與 nonleaf relocation section 僅接受 REL／RELA 類型。異常為 `result: invalid`，不轉載其 equal 值；正常 diagnostic 為 `result: incomplete`，保留各案例 ambiguity 與 nonleaf 比較結論，均不是批准，也不代表所有七 leaf guards 均已執行。無論結果或錯誤，總狀態為 `passed: false`，exit 1。支援普通及 `-O` 執行，不以 `assert` 實作 guard。

目前未找到在本次審計前預先固定、可作為信任輸入的 `run-work-01` 四個八 leaf ELF SHA-256 pins；不可從本次讀取的檔案自行生成並當成事前核准。因此本入口**不聲稱已核對八 leaf ELF**。舊七 leaf object-delta 程式內有七 leaf pins，但並不是八 leaf 的 pins。

尚缺：獨立事前八 leaf pins；10408 的完整 10-byte opcode、唯一 function symbol、四筆 relocation 含 index/link/info/addend/offset、undefined witness；139aa 唯一 caller relocation 與 JAL；其餘七 leaf guards；基線 selected/nonleaf 實際 section bytes 比較與唯一例外；真實 ELF mutations 及精確錯因；來源與 flags provenance。未解決時均 fail-closed。原有 diagnostic 的歧義不能豁免。

```
python -B experiments/v4160-eight-leaf-audit/audit.py
python -O -B experiments/v4160-eight-leaf-audit/audit.py
python -B experiments/v4160-eight-leaf-audit/test_audit.py
python -O -B experiments/v4160-eight-leaf-audit/test_audit.py
```

測試包含代表性的 nested mutation，並非逐欄完整覆蓋。沒有改動舊實驗或 src；不執行韌體或硬體。這只是部分實作，不是要求的完整 audit 或 mutation 測試。
