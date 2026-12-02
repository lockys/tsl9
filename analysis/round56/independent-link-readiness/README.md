# R56 完整連結準備度：仍不足以產生可燒錄 BIN

本審查只讀既有 ELF、來源與 relocation metadata，沒有編譯、執行或模擬 target，沒有讀新的 original body/data，沒有網路或硬體操作，也沒有接觸目的地 build。先固定 R55 實際交付的原120分類，再獨立核對 R56 新 ELF 的118 delta；兩份收據分開保留。

[原120完整證據](inventory-120.json) SHA256 `5f41a0e882c42cf975c22257579fed63b9b15f65d1fb37e66d3b85309cf90ea5`，原產品是 R55／310members／221inputs，manifest `1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5`。R55 root verification SHA256 `f43cc57ba317264d1b04c9c1d48a5525131b97e876599eeb7083057274f90ba2`。核對53份實際交付 native來源/驗證器，以及兩語各25個 workspace raw ELF＋1個平台 ELF；所有來源和產物 hash 在讀取前後保持。沒有重跑 native producer。

| 類別 | R55 原120 | R56 staged118 | 證據含義 |
| --- | ---: | ---: | --- |
| 直接被呼叫的未重建code | 65 | 65 | 實際JAL/JALR call relocation，功能/ABI仍未證 |
| 僅被取址的未重建entry | 8 | 6 | 位址用途與原始prototype不等於已證callback ABI |
| 同時被直接呼叫及取址 | 1 | 1 | 13B5C：RF取址＋105C8直接呼叫，保持排除 |
| 原數值data身份 | 36 | 36 | 33個0x2000… state位址、3個data/table位址，均未配置storage |
| linker/ROM契約 | 6 | 6 | data/bss五邊界＋resident ROM handoff |
| opaque位址 | 4 | 4 | 1051C、1041A、104AE、199FC，不推定角色/內容 |

兩語分類、每個UND的引用次數、caller、relocation種類、原數值base/addend及實際來源行均一致。原data/table位址僅為19A94、1A76C、opaque1A334的 metadata 身份；沒有讀取內容或單獨hash。HI addend範圍不是物件大小，也不涵蓋所有動態index/dereference。

## 已閉合與未閉合

- **入口與clock的 native C連結已閉合一段。** image entry→reset、reset→sc_native_init均有既有符號及call證據。sc_native_init→tsl9_sc_native_core的8B AUIPC/JALR已被同section提前resolve，不留relocation；本審查僅靜態解碼既有重建ELF確認兩語都在shim+26正確指向core，沒有執行指令。core→sc_run有type19，native_backend的兩個函式位址也已定義。這不能證明MMIO時序、HSE/PLL成功、總stack或實體中斷行為。
- **reset→Runtime尚需外部ROM契約。** MEPC指向已定義__tsl9_runtime_entry，但控制流仍跳到未綁定__tsl9_rom_entry。五個data/bss linker邊界同樣未定義。不能把設定MEPC當成resident ROM已執行mret或已接受新映像。
- **922E的15個直接callee都已定義。** metadata direct圖走到113個已定義函式，仍有兩個直接未重建callee：935C、19736；兩者仍在保護範圍，不擴讀。Runtime入口的direct圖還經main/CAN/14AF8到更多未重建code。此圖不把任意指標當可執行callback，也不宣稱完整動態可達性。
- **GP/SP仍為固定原數值。** target_reset.c的GP=0x20004000、SP=0x20010000不是目前UND；有131條顯式GP來源行。若任意更動linker data/bss佈局，這些存取不會自動跟著搬移。沒有原initialized data與所有pointer relocation/init依賴的完整證據，不能靠清零或猜分配來完成bootstrap。
- **ROM與RAM provider不會全部顯示成UND。** 來源有186條顯式register-transfer行，包含ROM slot呼叫及內部computed跳轉，不能把186當外部API數。main讀0x20000000的函式指標、BB讀0x20000004、LLE讀GP+384；其實體初始化、ABI、保存寄存器與同步/retention仍未證。
- **向量/IRQ artifact已保存，物理ABI未證。** 82words/62個defined FUNC引用、舊IRQ本體、MEPC relocation及441RO保持。BB/LLE依賴原硬體context/PFIC假設；LLE的128B框架與clock shim48B外加Ccore stack不構成最壞stack預算證明。有效向量長度、模式、placement與實體IRQ行為仍是外部證據缺口。
- **沒有最終ET_EXEC/BIN。** 現有是entry=0的ET_REL；沒有完整linker script、所有storage與內容、最終relocation/range檢查、BOOT/CRC/映像格式及BLE OTA接受證據。零UND本身也不能補足上述間接依賴。

## 真正能降低風險的下一步

1. **先做memory/GP/linker witness清單。** 用已存在metadata固定每個數值身份、已觀察offset、互相重疊/共用關係，以及尚未知的extent/lifetime/init provider。GP prefix、RAM callback、33個state與3個table身份要分開列出；不能把觀察到的地址或舊data/BSS coverage當可任意配置的storage。這比再消除數個leaf UND更直接降低開機風險，且目前可完全離線進行。
2. **保留resident ROM gate，整理所需證據。** 明列handoff、ROM slot ABI、register-state、callback ownership/retention與實際resident identity的來源；SDK候選或符號名字不能證明實體ROM。缺證時維持未綁定，不填dummy、不改走另一條handoff、不宣稱BOOT相容。
3. **初始化的935C/19736缺口要誠實保留。** 兩個是實際transitive direct blocker；本輪不擴讀其身分資料鏈，也不能用跳過/固定返回值換取「init完成」。
4. **功能影響最大的安全調查候選是15378及BLE consumer/provider契約。** 15378在111D2有兩個直接callsite；既有metadata已揭示未讀branch-table依賴，先整理完整scope/表extent與callee清單，不能假定是可輕易補完的leaf。87C4有三個取址site，對BLE傳送鏈影響大，但其body仍排除；可先把已存在transport合約與實際provider schema/生命週期對表，不能把host model等同native或實體BLE。106EC..109DC延後家族維持延後。其他大多一個direct site的未知handler，單憑fanin不足以宣稱哪個最安全/最短。
5. **final placement前做嚴格離線約束檢查。** 完整callee/data證據具備後，檢查GP相容性、data/BSS/stack/向量alignment與互斥、JAL範圍、C.J/C.JAL範圍、AUIPC HI/LO/自身anchor與signed branch-table差值；使用實際linker配置，禁止製造dummy地址/函式來強行產生ET_EXEC。這是後續工作提案，本輪沒有連結或產BIN。

## R56 staged delta（尚未交付的獨立核對）

[118 delta證據](delta-118.json)只讀parent已產出的26component ELF，沒有編譯。兩語只移除13156、13CC8，沒有引入新UND。新增stronghidden tsl9_internal_ble_frame_8cfa與舊private8CFA共用同section/value/280B body。舊254distinct bodies／280FUNCnames／26aliases、24個raw component SHA、441RO/vector/IRQ/MEPC都保留。原878 relocation中876不變，兩個舊HI23改為同名新FUNC的精確section/value，各LO仍指其自身HI；新增8條relocation。新4個authored函式只核實際ELF大小/call/pair schema，不宣稱本worker重新驗了original body。

| 語言 | bytes | staged SHA256 |
| --- | ---: | --- |
| C | 97336 | db5b38dd288fab2ac897ce48902e431a04b5ab45e071ec8114b5371721c095f0 |
| C++ | 97456 | a8123165905fc85aca9ef7a5fa1f27862bcc0327e5b2cec32d69a81beea19ffb |

staged totals：55public／27hidden／118UND／886relocation／441RO／258distinct bodies／285FUNCnames。封存時live product仍R55的310/221，不能把staged結果回寫成R56已交付/目的地已通過。Parent之後自行驗證copy與目的地檢查。

[原120重現腳本](audit_readiness.py)、[delta重現腳本](audit_delta.py)及[最後唯讀收據](final-audit.json)保留來源/ELF hash與phase；目前結果是confirmed metadata，硬體/ROM/動態行為與BIN接受度仍unknown。

## 原120逐項分類

下表每一項均有[完整證據](inventory-120.json)中的sites/source_evidence與原metadata來源。數值base只表示已核metadata的原身份，不是已決定的新placement。R56僅閉合兩個標示項目。

| Symbol | 分類 | refs / callers | 原數值base | 既有caller／來源行 | R56 |
| --- | --- | ---: | --- | --- | --- |
| `__tsl9_ble_connections_36` | 數值data身份 | 4 / 2 | 0x2000bfe8 | tsl9_runtime_unported_12388, tsl9_service_events_slot_10c16; target_ble_service_events:39 | UND |
| `__tsl9_ble_service_callbacks` | 數值data身份 | 1 / 1 | 0x19a94 | tsl9_runtime_unported_8e82; target_ble_platform:220 | UND |
| `__tsl9_ble_service_state_12` | 數值data身份 | 10 / 3 | 0x2000bfc4 | tsl9_runtime_unported_12388, tsl9_service_events_dispatch_111d2 (+1); target_ble_service_events:235 | UND |
| `__tsl9_ble_service_state_24` | 數值data身份 | 6 / 3 | 0x2000bfd0 | tsl9_runtime_unported_12388, tsl9_service_events_scan_10c48 (+1); target_ble_service_events:83 | UND |
| `__tsl9_ble_state` | 數值data身份 | 2 / 2 | 0x2000b18c | tsl9_runtime_unported_8e82, tsl9_ble_frame_8cfa; target_ble_platform:63 | UND |
| `__tsl9_bss_end` | linker/ROM契約 | 1 / 1 | 未綁定 | tsl9_reset_entry; target_reset:29 | UND |
| `__tsl9_bss_start` | linker/ROM契約 | 1 / 1 | 未綁定 | tsl9_reset_entry; target_reset:28 | UND |
| `__tsl9_can_aux_state` | 數值data身份 | 1 / 1 | 0x2000c1b4 | tsl9_runtime_unported_12b9c; target_bus_init:58 | UND |
| `__tsl9_can_rx_slots` | 數值data身份 | 3 / 3 | 0x2000c034 | tsl9_periph_can_enqueue_129d8, tsl9_entry_can_consume_12a68 (+1); target_bus_init:47 | UND |
| `__tsl9_can_status_record` | 數值data身份 | 1 / 1 | 0x2000c28c | tsl9_runtime_unported_c612; target_can_transmit:327 | UND |
| `__tsl9_config_records` | 數值data身份 | 5 / 3 | 0x2000c790 | tsl9_runtime_unported_14a54, tsl9_runtime_unported_82c8 (+1); target_ble_service_events:566 | UND |
| `__tsl9_data_end` | linker/ROM契約 | 1 / 1 | 未綁定 | tsl9_reset_entry; target_reset:19 | UND |
| `__tsl9_data_load` | linker/ROM契約 | 1 / 1 | 未綁定 | tsl9_reset_entry; target_reset:17 | UND |
| `__tsl9_data_start` | linker/ROM契約 | 1 / 1 | 未綁定 | tsl9_reset_entry; target_reset:18 | UND |
| `__tsl9_feature_state_bed0` | 數值data身份 | 1 / 1 | 0x2000bed0 | tsl9_feature_init_a936; target_feature_init:93 | UND |
| `__tsl9_feature_state_bee0` | 數值data身份 | 1 / 1 | 0x2000bee0 | tsl9_feature_init_aed6; target_feature_init:115 | UND |
| `__tsl9_feature_state_beec` | 數值data身份 | 1 / 1 | 0x2000beec | tsl9_feature_init_b46a; target_feature_init:209 | UND |
| `__tsl9_feature_state_befc` | 數值data身份 | 1 / 1 | 0x2000befc | tsl9_feature_init_c25a; target_feature_init:231 | UND |
| `__tsl9_feature_state_bf18` | 數值data身份 | 1 / 1 | 0x2000bf18 | tsl9_feature_init_c516; target_feature_init:257 | UND |
| `__tsl9_feature_state_bf24` | 數值data身份 | 1 / 1 | 0x2000bf24 | tsl9_feature_init_cd08; target_feature_init:291 | UND |
| `__tsl9_feature_state_bf34` | 數值data身份 | 1 / 1 | 0x2000bf34 | tsl9_feature_init_cf4c; target_feature_init:313 | UND |
| `__tsl9_feature_state_bf44` | 數值data身份 | 1 / 1 | 0x2000bf44 | tsl9_feature_init_d0cc; target_feature_init:355 | UND |
| `__tsl9_feature_state_bf58` | 數值data身份 | 1 / 1 | 0x2000bf58 | tsl9_feature_init_d39c; target_feature_init:377 | UND |
| `__tsl9_feature_state_bf64` | 數值data身份 | 1 / 1 | 0x2000bf64 | tsl9_feature_init_df2e; target_feature_init:439 | UND |
| `__tsl9_feature_state_bf80` | 數值data身份 | 1 / 1 | 0x2000bf80 | tsl9_feature_init_ef6a; target_feature_init:461 | UND |
| `__tsl9_feature_state_bf8c` | 數值data身份 | 1 / 1 | 0x2000bf8c | tsl9_feature_init_f6fe; target_feature_init:483 | UND |
| `__tsl9_feature_state_bfa4` | 數值data身份 | 1 / 1 | 0x2000bfa4 | tsl9_feature_init_1000a; target_feature_init:585 | UND |
| `__tsl9_feature_state_c91c` | 數值data身份 | 1 / 1 | 0x2000c91c | tsl9_feature_init_1836c; target_feature_init:703 | UND |
| `__tsl9_rf_queue` | 數值data身份 | 10 / 3 | 0x2000c8a8 | tsl9_rf_queue_task_174cc, tsl9_runtime_unported_17650 (+1); target_rf_queue:237 | UND |
| `__tsl9_rf_queue_lookup` | 數值data身份 | 1 / 1 | 0x1a76c | tsl9_rf_queue_task_174cc; target_rf_queue:404 | UND |
| `__tsl9_rf_state` | 數值data身份 | 22 / 6 | 0x2000c79c | tsl9_rf_complete_171c2, tsl9_rf_retry_17216 (+4); target_rf_runtime:38 | UND |
| `__tsl9_rom_entry` | linker/ROM契約 | 1 / 1 | 未綁定 | tsl9_reset_entry; target_reset:48 | UND |
| `__tsl9_scheduler_slots` | 數值data身份 | 5 / 4 | 0x2000be08 | tsl9_sgpio_register_9102, tsl9_ble_scheduler_init_9058 (+2); target_ble_platform:306 | UND |
| `__tsl9_settings_c298` | 數值data身份 | 5 / 3 | 0x2000c298 | tsl9_settings_write_12f58, tsl9_settings_default_12f8a (+1); target_settings_load:562 | UND |
| `__tsl9_settings_c308` | 數值data身份 | 4 / 3 | 0x2000c308 | tsl9_settings_write_12d06, tsl9_settings_default_12d38 (+1); target_settings_load:161 | UND |
| `__tsl9_settings_c408` | 數值data身份 | 4 / 3 | 0x2000c408 | tsl9_settings_write_12ef6, tsl9_settings_default_12f28 (+1); target_settings_load:488 | UND |
| `__tsl9_settings_c490` | 數值data身份 | 4 / 3 | 0x2000c490 | tsl9_settings_write_12c5e, tsl9_settings_default_12c90 (+1); target_settings_load:54 | UND |
| `__tsl9_settings_c590` | 數值data身份 | 4 / 3 | 0x2000c590 | tsl9_settings_write_12d68, tsl9_settings_default_12d9a (+1); target_settings_load:235 | UND |
| `__tsl9_settings_c690` | 數值data身份 | 4 / 3 | 0x2000c690 | tsl9_settings_write_12e72, tsl9_settings_default_12ea4 (+1); target_settings_load:397 | UND |
| `__tsl9_settings_default_1a334` | 數值data身份 | 1 / 1 | 0x1a334 | tsl9_settings_default_12f8a; target_settings_load:625 | UND |
| `__tsl9_state_bfb4` | 數值data身份 | 11 / 9 | 0x2000bfb4 | tsl9_dispatch_mode_8294, tsl9_rf_cancel_1049a (+7); target_dispatch:127 | UND |
| `__tsl9_timer_state` | 數值data身份 | 28 / 5 | 0x2000bebc | tsl9_timer3_irq, tsl9_timer_start_9388 (+3); target_peripherals:184 | UND |
| `tsl9_control_reference_1041a` | opaque位址 | 1 / 1 | 0x1041a | tsl9_runtime_unported_107b2; target_dispatch_control:320 | UND |
| `tsl9_dispatch_reference_1051c` | opaque位址 | 3 / 1 | 0x1051c | tsl9_runtime_unported_14af8; target_dispatch:928 | UND |
| `tsl9_mode_reference_104ae` | opaque位址 | 1 / 1 | 0x104ae | tsl9_runtime_unported_105c8; target_mode_setup:186 | UND |
| `tsl9_mode_reference_199fc` | opaque位址 | 1 / 1 | 0x199fc | tsl9_runtime_unported_1291c; target_mode_setup:408 | UND |
| `tsl9_runtime_unported_1013a` | 直接未重建code | 1 / 1 | 0x1013a | tsl9_runtime_unported_14af8; target_dispatch:769 | UND |
| `tsl9_runtime_unported_102be` | 直接未重建code | 1 / 1 | 0x102be | tsl9_runtime_unported_14af8; target_dispatch:694 | UND |
| `tsl9_runtime_unported_106ec` | 直接未重建code | 1 / 1 | 0x106ec | tsl9_runtime_unported_14af8; target_dispatch:1444 | UND |
| `tsl9_runtime_unported_10754` | 直接未重建code | 1 / 1 | 0x10754 | tsl9_runtime_unported_14af8; target_dispatch:1397 | UND |
| `tsl9_runtime_unported_107c0` | 直接未重建code | 1 / 1 | 0x107c0 | tsl9_runtime_unported_14af8; target_dispatch:1418 | UND |
| `tsl9_runtime_unported_10840` | 直接未重建code | 1 / 1 | 0x10840 | tsl9_runtime_unported_14af8; target_dispatch:1455 | UND |
| `tsl9_runtime_unported_1087c` | 直接未重建code | 1 / 1 | 0x1087c | tsl9_runtime_unported_14af8; target_dispatch:1466 | UND |
| `tsl9_runtime_unported_10892` | 直接未重建code | 1 / 1 | 0x10892 | tsl9_runtime_unported_14af8; target_dispatch:1502 | UND |
| `tsl9_runtime_unported_10942` | 直接未重建code | 1 / 1 | 0x10942 | tsl9_runtime_unported_14af8; target_dispatch:1491 | UND |
| `tsl9_runtime_unported_10986` | 直接未重建code | 1 / 1 | 0x10986 | tsl9_runtime_unported_14af8; target_dispatch:1513 | UND |
| `tsl9_runtime_unported_109dc` | 直接未重建code | 1 / 1 | 0x109dc | tsl9_runtime_unported_14af8; target_dispatch:182 | UND |
| `tsl9_runtime_unported_11844` | 僅取址entry | 1 / 1 | 0x11844 | tsl9_runtime_unported_12388; target_ble_services:79 | UND |
| `tsl9_runtime_unported_13156` | 僅取址entry | 1 / 1 | 0x13156 | tsl9_service_events_pending_133fa; target_ble_service_events:626 | 已閉合 |
| `tsl9_runtime_unported_139e6` | 直接未重建code | 1 / 1 | 0x139e6 | tsl9_runtime_unported_14af8; target_dispatch:1148 | UND |
| `tsl9_runtime_unported_13b5c` | direct＋取址code | 2 / 2 | 0x13b5c | tsl9_rf_control_17048, tsl9_runtime_unported_105c8; target_mode_setup:169 | UND |
| `tsl9_runtime_unported_13cc8` | 僅取址entry | 1 / 1 | 0x13cc8 | tsl9_service_events_enqueue_13af0; target_ble_service_events:714 | 已閉合 |
| `tsl9_runtime_unported_15378` | 直接未重建code | 2 / 1 | 0x15378 | tsl9_service_events_dispatch_111d2; target_ble_service_events:309 | UND |
| `tsl9_runtime_unported_16c6c` | 僅取址entry | 1 / 1 | 0x16c6c | tsl9_runtime_unported_16dac; target_bus_init:159 | UND |
| `tsl9_runtime_unported_170e2` | 僅取址entry | 1 / 1 | 0x170e2 | tsl9_runtime_unported_17176; target_rf_timer:629 | UND |
| `tsl9_runtime_unported_1835a` | 直接未重建code | 1 / 1 | 0x1835a | tsl9_runtime_unported_14af8; target_dispatch:1187 | UND |
| `tsl9_runtime_unported_19736` | 直接未重建code | 1 / 1 | 0x19736 | tsl9_runtime_unported_8e82; target_ble_platform:69 | UND |
| `tsl9_runtime_unported_85e2` | 僅取址entry | 1 / 1 | 0x85e2 | tsl9_runtime_unported_8e82; target_ble_platform:259 | UND |
| `tsl9_runtime_unported_87c4` | 僅取址entry | 3 / 1 | 0x87c4 | tsl9_runtime_unported_8e82; target_ble_platform:96 | UND |
| `tsl9_runtime_unported_935c` | 直接未重建code | 1 / 1 | 0x935c | tsl9_runtime_unported_9e2c; target_config_storage:70 | UND |
| `tsl9_runtime_unported_9f6e` | 直接未重建code | 1 / 1 | 0x9f6e | tsl9_runtime_unported_14af8; target_dispatch:1211 | UND |
| `tsl9_runtime_unported_a5fe` | 直接未重建code | 1 / 1 | 0xa5fe | tsl9_runtime_unported_14af8; target_dispatch:586 | UND |
| `tsl9_runtime_unported_aac2` | 直接未重建code | 1 / 1 | 0xaac2 | tsl9_runtime_unported_14af8; target_dispatch:743 | UND |
| `tsl9_runtime_unported_ad16` | 直接未重建code | 1 / 1 | 0xad16 | tsl9_runtime_unported_14af8; target_dispatch:1096 | UND |
| `tsl9_runtime_unported_ad72` | 直接未重建code | 1 / 1 | 0xad72 | tsl9_runtime_unported_14af8; target_dispatch:1237 | UND |
| `tsl9_runtime_unported_aeec` | 僅取址entry | 1 / 1 | 0xaeec | tsl9_feature_init_af18; target_feature_init:152 | UND |
| `tsl9_runtime_unported_af66` | 直接未重建code | 1 / 1 | 0xaf66 | tsl9_runtime_unported_14af8; target_dispatch:845 | UND |
| `tsl9_runtime_unported_afc6` | 直接未重建code | 1 / 1 | 0xafc6 | tsl9_runtime_unported_14af8; target_dispatch:827 | UND |
| `tsl9_runtime_unported_b0f4` | 直接未重建code | 1 / 1 | 0xb0f4 | tsl9_runtime_unported_14af8; target_dispatch:301 | UND |
| `tsl9_runtime_unported_b168` | 直接未重建code | 1 / 1 | 0xb168 | tsl9_runtime_unported_14af8; target_dispatch:883 | UND |
| `tsl9_runtime_unported_b186` | 直接未重建code | 1 / 1 | 0xb186 | tsl9_runtime_unported_14af8; target_dispatch:732 | UND |
| `tsl9_runtime_unported_b250` | 直接未重建code | 1 / 1 | 0xb250 | tsl9_runtime_unported_14af8; target_dispatch:861 | UND |
| `tsl9_runtime_unported_b5ba` | 直接未重建code | 1 / 1 | 0xb5ba | tsl9_runtime_unported_14af8; target_dispatch:1014 | UND |
| `tsl9_runtime_unported_bc1a` | 直接未重建code | 1 / 1 | 0xbc1a | tsl9_runtime_unported_14af8; target_dispatch:1024 | UND |
| `tsl9_runtime_unported_c270` | 直接未重建code | 1 / 1 | 0xc270 | tsl9_runtime_unported_14af8; target_dispatch:1072 | UND |
| `tsl9_runtime_unported_c30e` | 直接未重建code | 1 / 1 | 0xc30e | tsl9_runtime_unported_14af8; target_dispatch:514 | UND |
| `tsl9_runtime_unported_c4aa` | 直接未重建code | 1 / 1 | 0xc4aa | tsl9_runtime_unported_14af8; target_dispatch:524 | UND |
| `tsl9_runtime_unported_c73e` | 直接未重建code | 1 / 1 | 0xc73e | tsl9_runtime_unported_14af8; target_dispatch:748 | UND |
| `tsl9_runtime_unported_c7c0` | 直接未重建code | 1 / 1 | 0xc7c0 | tsl9_runtime_unported_14af8; target_dispatch:758 | UND |
| `tsl9_runtime_unported_cd1e` | 直接未重建code | 1 / 1 | 0xcd1e | tsl9_runtime_unported_14af8; target_dispatch:268 | UND |
| `tsl9_runtime_unported_cd3a` | 直接未重建code | 1 / 1 | 0xcd3a | tsl9_runtime_unported_14af8; target_dispatch:278 | UND |
| `tsl9_runtime_unported_cdf4` | 直接未重建code | 1 / 1 | 0xcdf4 | tsl9_runtime_unported_14af8; target_dispatch:249 | UND |
| `tsl9_runtime_unported_cf62` | 直接未重建code | 1 / 1 | 0xcf62 | tsl9_runtime_unported_14af8; target_dispatch:780 | UND |
| `tsl9_runtime_unported_cfa8` | 直接未重建code | 1 / 1 | 0xcfa8 | tsl9_runtime_unported_14af8; target_dispatch:406 | UND |
| `tsl9_runtime_unported_d010` | 直接未重建code | 1 / 1 | 0xd010 | tsl9_runtime_unported_14af8; target_dispatch:615 | UND |
| `tsl9_runtime_unported_d0e2` | 直接未重建code | 1 / 1 | 0xd0e2 | tsl9_runtime_unported_14af8; target_dispatch:653 | UND |
| `tsl9_runtime_unported_d196` | 直接未重建code | 1 / 1 | 0xd196 | tsl9_runtime_unported_14af8; target_dispatch:791 | UND |
| `tsl9_runtime_unported_d1dc` | 直接未重建code | 1 / 1 | 0xd1dc | tsl9_runtime_unported_14af8; target_dispatch:922 | UND |
| `tsl9_runtime_unported_d25a` | 直接未重建code | 1 / 1 | 0xd25a | tsl9_runtime_unported_14af8; target_dispatch:911 | UND |
| `tsl9_runtime_unported_d2b0` | 直接未重建code | 1 / 1 | 0xd2b0 | tsl9_runtime_unported_14af8; target_dispatch:872 | UND |
| `tsl9_runtime_unported_d324` | 直接未重建code | 1 / 1 | 0xd324 | tsl9_runtime_unported_14af8; target_dispatch:957 | UND |
| `tsl9_runtime_unported_d420` | 直接未重建code | 1 / 1 | 0xd420 | tsl9_runtime_unported_14af8; target_dispatch:975 | UND |
| `tsl9_runtime_unported_d526` | 直接未重建code | 1 / 1 | 0xd526 | tsl9_runtime_unported_14af8; target_dispatch:1124 | UND |
| `tsl9_runtime_unported_d8fe` | 直接未重建code | 1 / 1 | 0xd8fe | tsl9_runtime_unported_14af8; target_dispatch:383 | UND |
| `tsl9_runtime_unported_d952` | 直接未重建code | 1 / 1 | 0xd952 | tsl9_runtime_unported_14af8; target_dispatch:683 | UND |
| `tsl9_runtime_unported_da56` | 直接未重建code | 1 / 1 | 0xda56 | tsl9_runtime_unported_14af8; target_dispatch:721 | UND |
| `tsl9_runtime_unported_dd7c` | 直接未重建code | 1 / 1 | 0xdd7c | tsl9_runtime_unported_14af8; target_dispatch:672 | UND |
| `tsl9_runtime_unported_ef8a` | 直接未重建code | 1 / 1 | 0xef8a | tsl9_runtime_unported_14af8; target_dispatch:443 | UND |
| `tsl9_runtime_unported_effe` | 直接未重建code | 1 / 1 | 0xeffe | tsl9_runtime_unported_14af8; target_dispatch:804 | UND |
| `tsl9_runtime_unported_f076` | 直接未重建code | 1 / 1 | 0xf076 | tsl9_runtime_unported_14af8; target_dispatch:816 | UND |
| `tsl9_runtime_unported_f714` | 直接未重建code | 1 / 1 | 0xf714 | tsl9_runtime_unported_14af8; target_dispatch:946 | UND |
| `tsl9_runtime_unported_f918` | 直接未重建code | 1 / 1 | 0xf918 | tsl9_runtime_unported_14af8; target_dispatch:988 | UND |
| `tsl9_runtime_unported_f932` | 直接未重建code | 1 / 1 | 0xf932 | tsl9_runtime_unported_14af8; target_dispatch:998 | UND |
| `tsl9_runtime_unported_fa58` | 直接未重建code | 1 / 1 | 0xfa58 | tsl9_runtime_unported_14af8; target_dispatch:1106 | UND |
| `tsl9_runtime_unported_fe0c` | 直接未重建code | 1 / 1 | 0xfe0c | tsl9_runtime_unported_14af8; target_dispatch:632 | UND |
| `tsl9_runtime_unported_fe58` | 直接未重建code | 1 / 1 | 0xfe58 | tsl9_runtime_unported_14af8; target_dispatch:642 | UND |
| `tsl9_runtime_unported_fef6` | 直接未重建code | 1 / 1 | 0xfef6 | tsl9_runtime_unported_14af8; target_dispatch:497 | UND |
| `tsl9_runtime_unported_ff48` | 直接未重建code | 1 / 1 | 0xff48 | tsl9_runtime_unported_14af8; target_dispatch:1054 | UND |
| `tsl9_runtime_unported_ff88` | 直接未重建code | 1 / 1 | 0xff88 | tsl9_runtime_unported_14af8; target_dispatch:555 | UND |
| `tsl9_runtime_unported_ffb2` | 直接未重建code | 1 / 1 | 0xffb2 | tsl9_runtime_unported_14af8; target_dispatch:335 | UND |

