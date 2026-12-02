# A968 mapping 順序唯讀診斷

重播（從任意目錄，Python 3）：

```
python -B experiments/v4160-a968-mapping-provenance/diagnose.py > provenance.json
python -B experiments/v4160-a968-mapping-provenance/test_diagnose.py
```

輸出僅至 stdout；重導向請選擇新檔案。腳本讀取既存 C/C++ baseline、run-01 unplaced、candidate-aliases、每個保存的 unit/localized object 和 TX composite 的符號順序及 SHA-256。沿用原 parser 與 baseline/aggregate hash 的本地 change-detection pin；這些不是外部認證。中間物和來源腳本未 pin，並不證明其確為當時 linker 所使用的 bytes。排序按 object 目錄名稱，**不是 linker 輸入順序**；每個物件內與兩層 aggregate 的 symbol ordinal 才是實際儲存順序。未重建、連結、修改 pin，亦未執行韌體或硬體。

## 觀察（兩種模式一致）

六個 multiset delta 各 count 1：移除 `.comment` `$d.45`、ABS `$d.46`；新增 `.comment` `$d.1`、ABS `$d.2`、`.comment` `$d.44`、ABS `$d.45`。全部 value/size/info/other 為 0。removed 兩個 key 各有 2 個實體，added `$d.1` 有 22 個、`$d.2` 有 25 個，而另外兩個各 1 個；count 是兩個完整 multiset 相減，**不是可以唯一配對的實體數**。

實際保存的 `state-leaf-reads/unit.o`：最後兩個 mapping 為 `$d.44` `.comment`、`$d.45` `.riscv.attributes`；`state-leaf-a968-pic/unit.o` 分別為 `$d.1` `.comment`、`$d.2` `.riscv.attributes`。run-01 unplaced 和 aliases aggregate 的對應 FILE 上下文順序一致，後者分別在 `.comment` 和 `SHN_ABS`，不能把 ABS 誤當成普通 section。這是對應的實際輸入／aggregate 局部順序證據，並非證明 linker 的普遍轉換規則。baseline aggregate 中 `state_leaf_reads.c` 上下文為 `$d.45` `.comment` 和 `$d.46` ABS；相同 key 另有 `main_runtime_family.c` 實體，baseline 中間物已移除。這些觀察與拆分 A968 後的計數變化相容，但 FILE 鄰接不是所有權憑證，亦無法由 multiset 差唯一指派被移除或新增的實體。因此輸出六筆均保留 constituent 歸因未知，不按猜測配對。

C/C++ 和 run-01 的兩個 aggregate 階段可觀察相同局部 mapping；這不是跨版本、工具鏈、輸入重排或重建的穩定性保證，suffix 不應當作穩定識別符。需保存並驗證 baseline constituent、完整實際輸入順序和 linker 轉換證據才可進一步縮小來源。本診斷不證明 bytes、重定位、最終鏈結或固件等價。
