# 10408 caller alias：有界本地觀測，fail closed

`policy.json` 是事後探索整理的固定政策（SHA-256 `640d28131a7b0cf7ff742dfbb83e1f70d7a7c603eaaa54571765a2a4564cdfda`），不是獨立先驗政策或外部認證。程式 pin 政策及前一診斷程式，透過其 pin 鏈讀取八個物件；輸出各物件路徑及 hash、target symbol 屬性、relocation owner/type/addend/offset 及 table link/info。數字 index 是各自物件內的 index。報告含原始 `st_info`、target symbol index、symbol table section index (`symtab_index`)、relocation section index、section type 數值（4=RELA、9=REL）、entry index 和 file offset、原始 `r_info` 與 `r_sym`；`type` 是 `r_info` 的低 8 bits。這些是 reference observations，不是 output 對政策或 build 的自我批准，不可用 report 自動批准政策。

固定 BIN 只讀一次，核對 76800 bytes、SHA-256 和 0x139aa 的 `efc0ffa5`，獨立解碼 JAL 的 signed displacement、rd 和 target 0x10408。這僅是 reference BIN，**不是 ELF final link**；ET_REL 物件的 raw JAL `000000ef` 尚未解析，不能等同 reference。

檢查範圍是精確名稱 `tsl9_events_external_10408` 的所有 relocation references，以及已定義 target 同 section、同 value 的其他 symbol 上 type 17/18/19 的保守檢查。遍歷 REL/RELA 並拒絕其他 symbol table；這不證明 only caller，也不能排除透過 section symbol 加 addend 或其他 undefined 名稱抵達等地址。不是全域 call graph、nonleaf 或 provenance 證明。

每個真實物件記憶體副本測試指令、relocation offset/addend、symbol type/binding/section、source section type 及重複 symbol table，所有錯因均精確完整比對。尚缺 relocation owner/site、relocation type/symbol index、target value/size/visibility、重複 target/source 名稱、link/info、額外 reference、真正多 RELA table 等突變；不宣稱完整 mutation 覆蓋。hash 不符不跳過。

執行 `python experiments/v4160-eight-leaf-caller-alias-proof/test_report.py` 會以 normal 和 `-O` 各自真正執行八物件及 64 個負例，從物件驗證報告原始欄位、index/entry bounds 和位元分解。全域 call graph 與 end-to-end 仍未解決。亦可直接執行 `python experiments/v4160-eight-leaf-caller-alias-proof/proof.py` 或加 `-O`。有限檢查通過時 `bounded_checks_passed` 為 true，`passed` 永遠 false，退出碼永遠 1。只做離線檢查，不執行硬體或固件；不批准任何 build、映像或來源。
