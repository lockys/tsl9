# R70 實際 memory layer：獨立來源／ELF metadata 審查

本包獨立檢查 staged `target_runtime_memory.c/.h`、runtime-memory linker plan／JSON、PowerShell verifier 與保留的 C／C++ producer ELF。歷史基線 R69、389 files／259 inputs／218 UND 精確綁 `prior-product`。父方在審核期間完成 R70 product-copy，因此另記 current manifest R70、397 files／264 inputs（只讀 manifest metadata），不宣稱本包已驗證 destination／analysis 發布。先前六檔設計審查包保持原樣。

結果與限制見 [evidence.json](evidence.json)；程式 [audit.py](audit.py) 不執行或編譯 target，不開啟原 carrier，不抽取、解碼或比較 opaque initializer payload。136B equality 僅引用父方 retained producer；本包獨立核對其 section metadata。ELF whole-object SHA 也明確標為父方 artifact identity，本包以 ELF tables、old code／RO read-set guards 核對獨立讀取部分，避免讀新 initializer payload。

實際核對內容：

- 37 個強 global 定義恰等於原 218 UND 中 36 個有 retained numeric origins 的 RAM 名稱，加 `data_load`。所有 origins 再從 baseline PC-pair metadata 獨立推導，沒有僅信新 JSON 的自述。
- `data_load` 為獨立 136B A/PROGBITS OBJECT；`data_start` 為 RAM offset0、136B OBJECT；其餘 alias 是 size0 NOTYPE，`bss_end` 是 offset35152 的 one-past point。local NOTYPE base 的修正有實際 ELF 型別支持。
- 唯一非空 allocated writable section 為 35152B WA/NOBITS，alignment4；沒有額外 RAM allocation／函式。原 RO1441B 保留，加新 initializer 的 metadata136B，共1577B。此整個 NOBITS 容器不能稱原 BSS，前136B仍是 reset copy destination。
- 原328個 FUNC names／metadata／original-VA relationships 保留；所有 known-layout groups 的 old code／RO bytes 經 compiled sections 比較保持。1830條 relocations 在允許的37個 U→D轉換後逐筆相同，LO anchors 仍按實際 section／offset 正規化。
- remaining UND 精確為 baseline set 減上述37 names＝181。`__tsl9_stack_top` 與 `__tsl9_rom_entry` 保持 UND；strict retained diagnostic 明列全部181，沒有 executable。沒有把原始 stack point、低RAM provider、opaque Flash 或ROM 綁成新 storage。
- 六項有限 metadata 反例拒絕錯誤 alias 型別／origin、stack 冒充 alias、額外 writable allocation、無故消失 UND 與 relocation 差異。它們只驗 checker 條件，不是韌體測試。

此範圍未發現實際阻斷。來源/schema、included linker plans 與平台來源都有逐檔 guard；carrier 是相對模型目錄外部的明確 retained input，父方記錄 whole-carrier guard，本包不重新開啟它。這只能支持 staged input closure，不能預先宣稱最終目的地已自包含或已交付。

仍不成立的主張：136B 原樣保留不回復 C 型別或其中 pointer relocations；symbol／NOBITS backing 不提供 resident ROM、RAM0／4／8、GP384 的值或 ABI，不證明 heap／stack extent、物理容量、最終 VMA／LMA、BOOT／IRQ／OTA。此 layer 仍是 ET_REL，並保留明確 false 的 readiness 欄位。

封存收據：[final-audit.json](final-audit.json)。封存後停止寫入本包；不改舊 seal、parent source／verifier 或產品。
