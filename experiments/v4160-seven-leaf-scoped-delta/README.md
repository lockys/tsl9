# 七／六 leaf scoped delta：部分診斷，未批准

這不是完整的保留身分語義 guard。程式永遠以 exit 1 結束；即使選定欄位相等也不批准。沒有從自身輸出產生白名單。離線使用舊診斷程式（另 pin 其 SHA-256）、其已 pin 的 parser 與八個 ET_REL；pin 是本次輸入身分，不是獨立信任根。沒有修改舊實驗、正式 src 或執行韌體。

四對實測：非 D754 alloc section 依唯一 section 名稱對應後，所選 name/type/flags/address/alignment/size/bytes 均相等；NOBITS 比對 type/size，不宣稱有檔案 bytes。各物件若有任何重名 section 則拒絕。這只是選定欄位的比較，不能證明 source object 的 origin；未比較 alloc section 的 link/info/entry_size 等其他欄位。

D754 section 六 leaf 為 `.text.tsl9_state_leaf_entry_d754`，bytes `1385c10f8280`、size 6；七 leaf 為 `.leaf_d754`，bytes `37050000130505008280`、size 10；兩者 flags 6、type 1、alignment 2。七 leaf 多出 offset 0 的 type 26 與 offset 4 的 type 27，均指向 hidden undefined `d754_witness`，各 offset 同時有 type 51 指向 null symbol。這是真實差異，不是等價性證明。

四對的完整 symbol 多重集（section index 換成唯一 section 名、特殊 index 保留）six-only/seven-only 數分別為 17/21、17/21、18/22、18/22；relocation 分別為 0/4、0/4、1/5、1/5。aliases 中 `.text.tsl9_events_139d6` offset 6 type 17 指向的 `tsl9_events_external_d754` symbol owner 從舊 leaf 換成新 leaf；此 caller relocation 差異原樣保留。其他 symbol 差異包含 leaf function size/owner、section symbol、`state_leaf_d754_gp.c`、hidden undefined witness，以及多個 `$x`/`$d` 名稱重編號；aliases 另有 alias owner 差異。完整具體記錄可由 stdout 取得，並未將這些差異當作可接受。

**尚缺**：未驗證 relocation target 的同欄位重複 symbol uniqueness，也沒有按適當 section 分組建立完整 symbol identity 對應；parser 不暴露 relocation symbol index，無法證明有相同欄位的不同 entry 是同一身分。未完整檢查 ELF header 與 section link/info 關係，未對非 D754 relocation、symbol 的預期差異建立獨立審核的精確 fail-closed policy。無法推斷最終連結、placement、relaxation、執行行為或原始 object 來源。測試只對實際非 leaf alloc byte 做二進位 mutation；relocation/owner/symbol 測試只改記憶體記錄而非原始 ELF，也只驗證差異報告，不是完整拒絕 guard。完成前不可作為接受條件。

```sh
python -B experiments/v4160-seven-leaf-scoped-delta/diagnose.py > scoped-diagnostic.json
# 上面刻意 exit 1
python -B experiments/v4160-seven-leaf-scoped-delta/test_diagnose.py
python -O -B experiments/v4160-seven-leaf-scoped-delta/test_diagnose.py
```
