# 下一步需要的原機契約

1. 從已保存的實際原始指令繼續追 BF88 三個 pointer 的 state／counter／alias，
   只有能證明首次讀取前的條件，才縮小讀域；17／17／53 的寫入常數本身不足。
   `F0BC` 形成 `2000BF84` 並在 `F0C4` 傳給 slot `40048` 的未知 ROM callee，
   當時 a1=0、a2=12；該 pointer 鄰近包含 BF86／BF88，不能假設沒有 opaque state writer。
2. 保留 `1A078`、`1AAE8`、`1AB48` 的完整首次讀取缺口；來源不足時停止提供 carrier，
   不用讀後的 mask/modulo、padding 或其他版本補足。
3. 16 個 opaque ROM 參數仍需原機 resident table/body 與 callee／callback／record 契約。
   現有候選 V1.40 header、V1.30 host model 與 partial saved bytes 不能證明原 Runtime V1.3 ABI。
4. 原機晶片、啟動、IRQ、低 RAM 初始化／stack、BOOT 與藍牙 OTA 相容性要逐項驗收。
   使用者目前無法讀取晶片印字，不重複要求；維持離線工作及未通過前不可燒錄的界線。

下一輪從本輪已獨立審查並交付的 actual ELF／receipt 繼續；不得直接把 numeric witness 轉 BIN 當成韌體。
