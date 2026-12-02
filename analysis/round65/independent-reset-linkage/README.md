# R65 reset linkage: retained metadata audit

範圍是R51已保存的183FE..18492 reset報告、R64的`runtime_memory_layout`／`target_reset`來源，以及R64兩語ELF符號和重定位。沒有讀原BIN、canonical、新原碼或初始化資料；沒有編譯、執行或模擬target、網路或硬體操作。沒有修改產品、導航adapter、sidecar或任何舊封存。

[reset-evidence.json](reset-evidence.json)保存原契約與提議；[linkage-evidence.json](linkage-evidence.json)保存實際R64 C/C++ metadata。基線為已交付R64的361files／246inputs，manifest `7854044b990b2b20e093d787159a1235bc794309f2ec1e1279f96b70efabfb9e`。此worker核對保留的copy/readback receipts，**沒有重新hash目的地所有產品**，也不把R65提議當成已編譯產物。

## 真正的六組PC-relative pair

R51的`PC_relative_arithmetic`與R64 RML來源的decoder offsets相符。每組應保留4B AUIPC＋4B ADDI、type23 HI20＋type24 LO12_I；每個low relocation必須指向自身對應的AUIPC anchor。

| offset | 原HI PC | 角色 | 提議符號 | 原數值目標 |
|---:|---|---|---|---|
| 0 | 183FE | GP | `__tsl9_data_start`，共用既有符號 | 20004000 |
| 8 | 18406 | SP | `__tsl9_stack_top`，新增真正UND | 20010000 |
| 16 | 1840E | data load | `__tsl9_data_load` | 1A7E0 |
| 56 | 18436 | BSS end | `__tsl9_bss_end` | 2000C950 |
| 102 | 18464 | vector address | `__tsl9_vector_table`，已defined | 8038 |
| 122 | 18478 | runtime MEPC | `__tsl9_runtime_entry`，已defined | 8FE6 |

原18416／offset24是4B `mv a1,gp`。原1841A／offset28是4B `addi a2,gp,136`，原18432／offset52是4B `addi a0,gp,136`。所以**data-end和BSS-start都不是PC pair**。精確native表示應移除`__tsl9_data_end`和`__tsl9_bss_start`兩個native relocation targets，而不是只移除後者；RML兩個不同邊界角色仍須分別驗證，數值都為20004088。

原18474／offset118是4B `JAL rd1`到1849E，應用type17引用已defined的`sc_native_init`。原18484／offset134是4B `JAL rd0`到40000，引用`__tsl9_rom_entry`；不能改成會多寫暫存器的間接跳轉、一般C call或虛構可呼叫provider。

提議的reset共有6組pair＋2個JAL，**14relocs＝6×HI23＋6×LO24＋2×JAL17**。真UND為5個：data-start、stack-top、data-load、BSS-end、ROM-entry。clock、vector、runtime入口已在其他component定義。LO anchor正確不代表高低opcode、register、立即值或原寬度可以放寬。

## 148B區域與既有default entry

R51保留報告記錄40instructions／148B，最後三個指令為18488 MRET4B、1848C MRET4B、18490 self-loop2B。

| 表示範圍 | 大小 | 用途 |
|---|---:|---|
| 183FE..18488 | 138B／37ops | reset主prefix，最後是ROM JALx0 |
| 18488..1848C | 4B／1op | 單獨表示已觀察internal MRET字；目前沒有native symbol |
| 1848C..18490 | 4B／1op | 共用既有`tsl9_default_irq_1848c` |
| 18490..18492 | 2B／1op | 共用既有`tsl9_default_irq_18490` |

主prefix／internal字的拆分是重建表示，不能聲稱已找到原ABI函式符號或證明suffix會執行。1848C與18490則分別有已保存的vector word2、word3獨立入口證據。兩個既有local FUNC有各自section，size4／2，原本體identity已由R64 producer保留；新增18488不能再宣告或複製這兩個default。

目前R64 `target_reset.c`仍inline兩個MRET和self-loop，而vector component也各自保存1848C／18490入口。因此沒有同名symbol collision，卻有**同一原範圍的重複表示**。提議的新reset component只保存138B prefix＋第一個internal MRET4B，共142B code；其餘6B共用既有vector本體。

RML仍要求148B連續reset shape（包含全部suffix），六組pair offsets也依此定義。ET_REL的不同sections不證明最終138＋4＋4＋2會連續放在原順序；這須由最後linker layout與獨立檢查處理，不能將142B component本身當成完整148B image。

## 實際R64 linkage與變更預算

兩語aggregate均為138820B、SHA `233fba31eb1397042818434399d3663e8be1cd3ce6a126ee73c9c4113cd2d7d9`。reset component兩語均1756B、SHA `7c41ad9bab49eab8942c9163be1d4b5078a034f4a3653aa09126d99f43297dba`，目前reset FUNC為154B。這些是容器與FUNC大小，並非物理Flash配置。

目前16relocs為7HI23＋7LO24＋CALL_PLT19＋JAL17。掃描全部32component的**metadata**確認只有以下兩個incoming binding：

- image-entry section offset0／type17 → `tsl9_reset_entry`；`tsl9_image_entry`為4B FUNC，來源是`j`，vector word0指向此真入口。
- reset section offset120／type19 → `sc_native_init`；aggregate中clock為已defined的234B FUNC。

vector table328B、runtime entry18B也已defined。提議將clock call改成原offset118的4B JAL17，並將runtime pair／ROM jump恢復到offset122／134；不能只改allowlist而容忍舊8B CALL_PLT。

`__tsl9_data_end`與`__tsl9_bss_start`目前各只有reset中的一筆HI引用；`__tsl9_stack_top`目前完全不存在。其他component維持時，移除2個真UND、新增1個真UND，使aggregate **222→221**。這是原指令／linker契約整理，不是新增命令功能、ROM provider或實機相容進度。

## 仍未確認

GP/data-start與SP/stack-top必須由linker明示提供，並符合原數值與對齊；不提供dummy array、不推論physical RAM、可用stack大小或heap。data copy仍為fresh LW→SW、34個word；BSS zero為8754個word，只有正常完成與原guard條件下成立。RAM0／4／8不在原copy／BSS區域；GP384在BSS內的清零不會建立有效callback。

原CSR寫入／set、mtvec mode bits、MEPC及ROM handoff數值是保留metadata事實；實際resident ABI、MRET效果、硬體IRQ模式、初始化資料與OTA接受流程仍未證實。JAL的實際連結距離、指令寬度、section順序與原暫存器狀態還需後續真artifact核對。

## 封存

`analyze.py`重用已sealed R64的pure ELF metadata reader，只解析headers、symbols、strings及relocs；讀取R51報告的reset code metadata，從不開啟原BIN／canonical。`seal.py`回讀81個guard、有限host metadata反例與本包member後只寫一次final-audit，總6個non-build files。導航sidecar的父方identity `52fd2788f9d65c59a2f4cf60a046598efe050365d2fc0642428a90d6abb1977`僅作保護邊界記錄，沒有把它冒認成本worker重新核驗結果。seal後停止寫入。
