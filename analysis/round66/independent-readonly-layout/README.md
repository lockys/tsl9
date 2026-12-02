# R66 retained readonly placement map

此包僅讀已保存R65 native source／ELF metadata、original-code atlas與產品manifest，沒有fresh讀原BIN、canonical、初始化資料、resident ROM或受保護callee內容。沒有編譯、執行／模擬target、連網、硬體或全域修改；R65產品與舊封存未改。

基線367files／249model inputs，retained manifest SHA `5de9d7a75fd8d18293eaff79809d02842aa0cf3a669ba507a48a2937abc7bdba`。本worker核對此manifest與全部249個C/H/PS model inputs、platform producer的非BIN source guards及C/C++ ELF identities；沒有將retained manifest核對冒認成目的地全產品重新驗證。原BIN guard只引用retained receipt，沒有重新開啟BIN。

## 全部1441B的確切來源

[readonly-map.json](readonly-map.json)逐區段保存original-base證據、獨立caller PC operand、input object／section／symbol、alignment、relocations、82個vector record與275個relative-table ordinal。[elf-evidence.json](elf-evidence.json)保存兩語metadata與來源section宣告行號。

| 原half-open範圍 | bytes | 真input section | alignment | 原base的另一個證據 |
|---|---:|---|---:|---|
| 8038..8180 | 328 | `.tsl9_vectors` | 4 | reset18464／18468 pair→8038 |
| 19A84..19A91 | 13 | `.rodata.tsl9_ble_advertising_19a84` | 1 | BLE init8EF6／8EFA pair→19A84 |
| 1A318..1A334 | 28 | `.rodata.tsl9_mode_table_1a318` | 4 | 1293E／12942 pair→1A318 |
| 1A33C..1A358 | 28 | `.rodata.tsl9_dispatch_mode_table_1a33c` | 4 | 14B0A／14B0E pair→1A33C |
| 1A358..1A378 | 32 | `.rodata.tsl9_dispatch_bits_table_1a358` | 4 | 150FE／15102 pair→1A358 |
| 1A378..1A76C | 1012 | `.rodata.tsl9_service_table_1a378` | 4 | 153EA／153EE pair→1A378 |

6個區段／5個source component正好1441B。每個區段均是PROGBITS、flags2（ALLOC，無WRITE／EXEC），其單一OBJECT symbol位於section offset0、size與區段完全相同，沒有readonly內FUNC或額外OBJECT別名。**原base由retained explicit original_va／original_base與原caller operand共同核對，沒有從section名字推地址。**

目前R65 ET_REL所有上述`sh_addr`仍是0，不能描述成已固定布局。TSL9名稱的bytes已包括在13B advertising descriptor內，沒有另外的string／compiler-backend readonly object；這只是目前native components的全部allocated readonly，並非整份原韌體的全部唯讀資料。

## 記錄與重定位

- 向量有82個4B record：20個retained zero record、62筆R_RISCV_32指標重定位、61個不同非零original target。每個target都對應已保存的真函式本體；共同handler與alias不另配置。
- relative表共有7＋8＋7＋253＝275個word，各保留一筆R_RISCV_ADD32與一筆R_RISCV_SUB32，共550relocs。最後一表253ordinals／171個不同case target；兩個小表有重複case，不能因為target相同而刪掉ordinal。
- readonly合計每語言612relocs＝62＋550。四個relative表是`case_label - table_base`，不是absolute pointer table；ET_REL中未套用的placeholder不代表最後original word值。

seal的獨立metadata pass逐一核對62個實際vector relocation與275個實際ADD/SUB pair：以ELF label/function section、value及已保存atlas計算其original code destination。此步沒有解碼text或data payload。20個zero record只核對retained producer metadata與沒有relocation，不宣稱再次讀取其4B內容。

## 函式、alias與間隙

R65 atlas有278個physical code body，ELF有321個FUNC name，差額43個alias均由section/value/size相同確認。本包對6個原readonly intervals逐一檢查，與全部278個included code範圍沒有重疊。readonly的6個OBJECT沒有額外alias或FUNC重複配置。

此陰性範圍僅限已重建且有atlas的code，不能推論未移植原碼／資料不存在。19A91..19A94的3B、1A334..1A33C的8B及其他gap都不屬於這1441B。1A334的opaque資料、19A94 callback table、version／initialized data與resident ROM保持opaque，不讀取、hash其單獨內容或用dummy bytes填入。也不能由AD alignment1推論周圍padding內容。

## 父方固定布局stage可採用的assertions

1. 精確KEEP上表6個已證input section，輸出ADDR與SIZEOF分別等於原base／size；對其餘alloc readonly輸入採fail-closed。不要把未知gap合成補零section。
2. vector保留328B／82ordinals與62筆指向真函式的重定位；relative表保留275個ordinal及ADD32−SUB32表達式。
3. 每個physical body只放一次，43個alias共享其address。保留AD alignment1與其他區段alignment4。
4. 原221個UND provider、data/layout／opaque位址依賴保持未解析。不能為了出BIN而配置未知payload或absolute provider。

本包只核對R65輸入與提議的placement契約；父方R66 fixed-layout ET_REL的實際ADDR／symbols／relocs仍由其真正產物另外驗證。即使這些檢查通過，也不是ET_EXEC、BIN、完整原碼、實體芯片／ROM／IRQ ABI或OTA燒錄證明。

## 可重現／封存

`analyze.py`只解析ELF headers、符號表、字串表和relocs，不讀取section payload內容作分析。manifest中的249個model source inputs全部size／SHA符合；所有guard保存在JSON，path aliases會分別列為guard record，不能把387個path guard誤稱387個不同source。

`seal.py`一次回讀全部guard、額外逐ordinal ELF metadata證明與有限mutation countercases，寫第6個檔案`final-audit.json`後停止。腳本不編譯或執行任何target。
