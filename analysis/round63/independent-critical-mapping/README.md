# R63 critical dependency triage與15378 mapping

本包只讀R62 retained source／ELF／receipt metadata、已授權15378 canonical operands及父方已保存table的metadata。沒有raw firmware、UID／VIN／憑證、引用payload內容或新callee body讀取；沒有編譯、target執行／模擬、網路、硬體、產品／stage／舊seal／Git／設定／記憶修改。

Parent提供的R62 baseline為349files／240inputs，manifest `3b5a452d877348e2283b75823a5cd3233500435b5e7630680dcb4b4e26f6f13a`、verification `23feb9506a6f3c33f92ce9ae35a104b70228c0d088c3019f19f1a0437af4b9af`、delivery `71828018f33e54be21b45f77d4f4791ce447dbd5388602b9fb4c4f0df03e0aac`。本包沒有操作destination，證據綁實際R62 retained inputs。

## 136 UND：依實際owner分類

`analyze.py inventory` 驗C/C++ aggregate UND集合相同，再解析31個C component物件的ELF headers／symbols／strings／relocations，核object與source SHA。每個UND都有實際relocation owner；沒有orphan。313個native UND relocation全部能對上retained original-site metadata，沒有無法定位原PC的項目。reset的六個layout／handoff角色使用R51既有reset operand metadata，不能把新glue的native offset直接加原reset base。

| primary role | distinct symbols |
|---|---:|
| direct-code callee | 66 |
| resident-ROM handoff | 1 |
| declared-code-address only | 5 |
| opaque-address only | 4 |
| data／layout address | 60 |
| 合計 | 136 |

Primary role不是唯一用途。例如13B5C同時有直接callee與address-reference用途；完整references均保留，不把一個名稱強制等同只有一種動態角色。五個declared-code-address only是16C6C、170E2、85E2、87C4、AEEC；只證existing source的function carrier／address reference，不證callback ABI或可呼叫。四個opaque address only是1041A、1051C、104AE、199FC；沒有讀其contents。

`dependency-evidence.json /symbols` 對每名保存source owners、actual native section／offset／type、caller、原PC、原target、metadata JSONpointer、declaration與bounded direct paths。source／component／aggregate ELF identities也完整保留。這是有具體範圍的link inventory，不是完整動態call graph。

## 優先順序不能只看command-dispatch數量

Body ledger有67個unresolved direct occurrences／66個distinct callees。其中62次／62名的唯一immediate owner是14AF8 command dispatcher；其餘5次如下：

| actual caller／site | unresolved target | 意義與界限 |
|---|---|---|
| HAL19736／19808 | 18CAA | BLE初始化鏈的protected identity dependency，保持opaque |
| service111D2／1123A、112B6 | 15378 | event primitive的兩個局部依賴；不證boot必經 |
| mode105C8／10612 | 13B5C | protected依賴；known path經poll／command dispatcher，非無條件startup prefix |
| config9E2C／9E5C | 935C | startup config鏈的protected identity dependency，保持opaque |

reset另有 `__tsl9_rom_entry`，其原JALx0 site18484→40000、實際native owner為target_reset.c；它不在body67計數中。其餘pure-code non-dispatch缺口除了15378，均是既定protected依賴，不應為降低總數而讀取或塞dummy body。

已知direct graph的可能路徑包括：

- `8FE6→922E→8E82→19736→18CAA`。
- `8FE6→922E→9E2C→935C`。
- `8FE6→8180→12A68→14AF8→105C8→13B5C`；這一路經runtime poll／command分派，不能當作boot必執行。
- `11844→111D2→15378`，以及 `111D2→15378`。

known direct graph沒有init／BLE-init到15378的完整direct path，但ROM callback／event／indirect edges仍未知，不能因此說15378在boot不會執行。兩個incoming也不是boot必要性的證明。source中可定位232個labelled indirect transfer sites；這只是本批source的bounded清單，沒有完整machine decode、沒有推定其target，更不能拿與舊188等parser數字的差異當進度。

## boot／BLE／OTA仍真正缺什麼

1. **Resident ROM與providers**：40000 handoff、ROM slot callability、RAM0／4／8的population及外部code的GP retention仍未有物理witness。R58已加入HAL的RAM8→GP384 cache writer；不能沿用R57舊時點「未找到cache writer」的negative，也不能把cache writer當RAM8 provider。R59公開ROM inventory只保留966個分散bytes，入口跳到未保留的6DD04；public V1.30不是實機ROM身分證明。
2. **reset/linker與data inputs**：五個data/BSS layout symbols、RAM地址carriers、HAL heap、opaque version／settings／event constants及19A94 service-callback table仍需有來源與layout證據。現在是ET_REL link inputs；不得用public header、假RAM配置、dummy pointer或假版本字串讓check看似通過。
3. **protected code與callback contracts**：18CAA、935C、13B5C、87C4／85E2等依既有範圍維持opaque，不讀身份或credentials。BLE registration有這些address/table operands；存在reference不證provider ABI。
4. **OTA完整性**：既有R30 README明載8CEC→13E6A仍是明確dispatch provider，未解碼此protected body、未略過授權。它屬既有host model的provider界線，不能冒充本31-component native graph的新直接edge。原始OTA acceptance／recovery、完整linked image、硬體與live行為仍無證據。

最有用的下一步是先把selected15378與當前link inputs精確封存、持續fail-closed provider／layout witness；若未來有另行授權的外部證據，只取resident-ROM identity、有限RAM pointer lifecycle／ABI與rollback acceptance，排除UID／憑證。這是所缺證據清單，本輪未做硬體或網路操作。

## 15378完整scope的dependency delta

父方選定 `15378..1611E`，canonical獨立核1419 instructions／3494B。209個literal j/jal中，2個是內部2B local j；對外207條全部4B（37 rd=ra／170 rd=x0），94個distinct targets。3個PC pairs為 `153D2→152D2`、`153EA→1A378`、`16110→99C6`。

父方table evidence保留253 ordinals／171 unique targets／1012B，reported raw SHA `17e17bcfd59251eafc6b2d9427c21149f7b60328b680b3d4ca90adfaa7e24e54`。本包只取metadata的counts／hash／body範圍，不使用raw_hex或ordinal word values，沒有獨立重算table raw SHA。完整table-aware CFG可達性的raw producer屬父方，非本包成果。

94個target中只有9個R62 native start definition，沒有interior-body overlaps：

| target | 既有本體／處理 |
|---|---|
| 843A | private tsl9_rf_enabled_843a，6B；需新strong hidden同體alias |
| 9770 | private tsl9_timer_mode_9770，12B；需新alias |
| 17048 | private tsl9_rf_control_17048，154B；需新alias |
| 12F58 | private tsl9_settings_write_12f58，50B；需新alias |
| 9102 | 使用現有hidden tsl9_internal_scheduler_register_9102，300B |
| 9432 | public tsl9_runtime_unported_9432，154B |
| 94E6 | public tsl9_event_reference_94e6，70B |
| 95EC | public tsl9_event_reference_95ec，74B |
| 17DFA | public tsl9_runtime_unported_17dfa，44B |

其餘85名都是新揭露的unknown direct-code targets，與prior UND numeric references沒有交集。另152D2／99C6只有新opaque address-reference證據，不讀body、不能逕稱callback；1A378 selected table需要正確的新定義／relocation契約，非任意替代資料。

所以本輪可閉合原 `tsl9_runtime_unported_15378` 一名，卻會揭露85個新direct-code缺口及2個address-only缺口。這是明確的scope／coverage擴展，不能用UND總數的升降宣稱完成度。完整new target set與逐site rd／width保留於 `scope-evidence.json`。

## Producer觀察更正

第一次inventory host assert把R51 metadata中的hex-string target直接與integer比較而停止；僅改成integer conversion。初始analyze.py SHA `b6ef705b43b8f330b46eceda21d08b2618593d2cb335cbd5641b508164508880`。final seal會把唯一更正反轉並核此SHA，因此舊preimage可由現存source精確重建；沒有改native／canonical／table／oracle。成功inventory與scope各跑一次，封存後停止修改本包。
