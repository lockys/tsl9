# R38 獨立scheduler native驗證

檢查通過，沒有發現scheduler原生指令或整合的阻斷錯誤。這是本機static／compile／ET_REL parsing，沒有執行原BIN、新scheduler或硬體。

## 來源與重現

[static evidence](static-evidence.json)固定Runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc、base8000與canonical SHA82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8。scheduler115條／300B逐條fresh r2、raw與canonical相符。

[RED](red-baseline-manifest.json)與[GREEN](green-baseline-manifest.json)各3檔，[platform](platform-baseline-manifest.json)22檔，來源／副本SHA前後相同。RED兩語各七個body都只有4B MRET、七個失敗、0reloc，保存在[stub-red](stub-red.json)。未放寬body長度或mask來通過GREEN。

[unit auditor](audit_native.py)自行從固定raw／canonical建立七個body、四個direct edges及三個PC pairs；[platform auditor](audit_platform.py)另編九物件並檢實際public callers。R33 ELF parser／primitive checker與R36 MEPC checker先核對封存SHA，只AST載入函式定義，不執行舊主流程。

NDK Clang18／ld.lld，RV32IMAC+Zicsr、ILP32、freestanding、no-relax，C11／C++17。JSON保留精確工具／source／object SHA、flags、commands與stack-usage，只做`ld.lld -r --no-relax`。

| 產物 | bytes | SHA256 |
|---|---:|---|
| unit C／C++ | 3056 | f503f79c79c4972fab97c189f123cc61c9ada295da956e9cc4b7a21781698343 |
| 九物件C | 25740 | 127797a57e45bde017bbb8ed29963cacc32490f881222cb4ca26059eff1ec387 |
| 九物件C++ | 25860 | 9bea8fd030611b378cf2c12dc6764b33352ffb9fd8a18a803c1dfed3e00b5b0f |

## 實際指令與ELF

unit2個stable public definitions、1個明列scheduler slots UND、10relocs、無非空SHF_ALLOC|SHF_WRITE或RELAX。七個body230條／648B，scheduler300B含9220 RET後12B。只移除六個PC instruction及四個direct edge必須重定位的立即數；每個site同時核對唯一reloc、type、rd／register、width、actual symbol section/value或明確UND、own HI anchor。其餘所有byte完全相同。

兩scheduler PC pairs9110／9114與9166／916A計出原2000BE08，以UND `__tsl9_scheduler_slots`、addend0重新連結。第三組9B4C／9B50是callback address、原9AB0，需解析到實際18B STT_FUNC；不能只數三組pair而混淆code與data identity。

兩個R17、兩個R45各自保留原width及rd；915C／91DA的2B JR t1沒有被mask，不能換成call。其餘mode全32-bit gate、SB8 stores、MUL32 overflow、DIVU625、三個task fresh reads與context/store順序均以未遮罩bytes保護，沒有把opaque ROM命名或推定ABI。

平台19 definitions／26UND／181relocs，舊93函式body與8個raw object SHA相同。原init的9B2C call與CAN consumer的9B14 call實際R17解析到64B／24B STT_FUNC；兩個歷史`unported_*`名稱現在是實際defined body，不靠dummy或絕對symbol填洞。

MEPC仍用HI23／LO24指向真實18B Runtime entry，t0接CSRW mepc,t0；328B unrelocated table、20個zero／62個pointer、53個default primitive及imageentry JAL全保留。完整symbol／reloc／slot／caller收據見[platform evidence](platform-evidence.json)。

## 尚未證明與範圍

- 原15×12B槽位範圍2000BE08..2000BEBC與Timer_state鄰接已確認；新`__tsl9_scheduler_slots`配置、alias、初始化、ownership、並行修改及callback/context lifetime仍未知。原BSS coverage不等於新版完整記憶體配置。
- ROM40050／40068／4022C／40058皆opaque；兩個tail raw結果與一個SEQZ結果不可混成統一success/failure。沒有使用候選header給它們猜名稱或prototype。
- 剩餘17個native callee與9個layout/data義務、residentROM／MCU、最終C.J／JAL／PC-relative range、IRQ與stack budget仍未閉合。
- GPIO六個body的深層語義由另一scope審查；本scope只作raw與binding整合核對。9B2C的end是9B6C，不包括接續Flash函式。
- 沒有完整scheduler runtime行為測試、最終BIN或BLE／CAN／Flash實體驗證。未執行或模擬原碼，也未執行新native碼。

[最後live audit](final-audit.json)核對61個source guard、28個object SHA與fresh ELF、三份snapshot與Markdown links。原R37／219files／af84…guard對照封存prior-product；現行R38／224files／4df9dfa1baa6a4b34371069a85806e1d41701920600434585e8c65cfbc8743b0單獨確認，收據記錄明確current參數。

全程離線、無安裝／網路／API／硬體，未讀13EFC／13F00／13E6A排除body，未處理UID／VIN。
