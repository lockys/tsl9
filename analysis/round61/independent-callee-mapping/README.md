# R61 已選callee的既有符號／operand mapping

本包只讀已授權canonical code operands與R60 frozen reconstructed source／ELF metadata，沒有新增raw firmware bytes、initialized data或下游original body讀取；沒有編譯、target執行／模擬、網路、硬體、Git、設定、記憶或產品修改。R60給定baseline manifest為 `2c5a3a9ff68fbe174e5d7d6186cc76bb6a303db4ddf6ad8d0d9aaaf5655e1d31`／337files／234inputs；本包不操作destination，封存身分綁實際保留的R60 source／ELF。

## 正式範圍與轉移

| 半開區間 | instructions | bytes |
|---|---:|---:|
| `8386..843A` | 68 | 180 |
| `10BDC..10C16` | 22 | 58 |
| `10CFE..10D2E` | 16 | 48 |
| `10D2E..10F74` | 207 | 582 |
| `17DFA..17E26` | 13 | 44 |
| `94E6..952C` | 23 | 70 |
| `10AF6..10B5C` | 40 | 102 |
| `17D52..17DFA` | 53 | 168 |

合計442instructions／1252B；每段以addr+size核連續性。`mapping-evidence.json` 只保留addr／size／opcode／jump，沒有canonical bytes／ESIL欄位。完整函式邊界由父工作與另一獨立問題確認，本包使用這些選定邊界作mapping，沒有冒認fresh raw CFG證據。

機器核得28個AUIPC+next-low pairs、15個跨root／external direct transfers（包含self call，不包含本函式內的local j分支）。3個2B transfer皆需真type45：

- `94EC`: C.JAL、rd=ra → `93EE`。
- `9524`: C.J、rd=x0 → `9388`，是tail；`9526`是後續指令位址，不能誤當此callsite。
- `17DF6`: C.JAL、rd=ra → `17D52`，是遞迴call，不能改成tail。

4個4B rd=x0 transfer為 `10EAC→9102`、`10F66→10AF6`、`17D76→9102`、`17E22→17D52`；另外8個4B transfer使用rd=ra。依此原生linker契約預期15direct relocs＋56HI/LO relocs＝71；這是供父工作實作驗證的預期，並非本包編譯結果。

`17D52`另在 `17D6E/17D72` 與 `17DD2/17DD6` 有兩組self-address pairs。應引用真正同體函式symbol與各自LO anchor，保留HI23/LO24；若assembler提前解算same-section差值，需用實際symbol relocation處理，不可寬鬆mask或固定舊PC。遞迴終止、stack界限與外部scheduler行為仍未知。

## 已有本體、alias與唯一未讀direct依賴

| 原target | R60 existing symbol／要求 |
|---|---|
| `8CFA` | `tsl9_ble_frame_8cfa`280B；已有global hidden `tsl9_internal_ble_frame_8cfa`，同section/value/size，直接共用 |
| `9102` | `tsl9_sgpio_register_9102`300B；已有global hidden `tsl9_internal_scheduler_register_9102`，直接共用 |
| `13CAC` | `target_ble_queue_callbacks.c` 的private `tsl9_ble_queue_route_13cac`28B；沒有global同體alias，需新增 |
| `12EF6` | `target_settings_load.c` 的private `tsl9_settings_write_12ef6`50B；需新增strong hidden同體alias |
| `93EE` | `target_rf_timer.c` 的private `tsl9_timer_prepare_93ee`68B；需新增strong hidden同體alias |
| `9388` | 同檔private `tsl9_timer_start_9388`68B；需新增strong hidden同體alias |
| `17A22` | R60 native body ledger與兩語ELF無對應origin／suffix symbol；保留新explicit UND，未讀body |

四個private functions在兩語ELF都為LOCAL/FUNC，沒有GLOBAL同section/value/size的另一名字。新增alias應為GLOBAL/HIDDEN/FUNC且同section/value/size，保留private原body、不複製code、不改回傳／寄存器契約。C的void carrier不證明物理ABI。

本輪原six roots已被R60引用的exact UND名字：`tsl9_runtime_unported_8386`、`tsl9_runtime_unported_10bdc`、`tsl9_runtime_unported_10cfe`、`tsl9_runtime_unported_10d2e`、`tsl9_runtime_unported_17dfa`；`94E6`原本僅address-reference名為 `tsl9_event_reference_94e6`。這些在R60 ELF都是GLOBAL/NOTYPE/UND。新本體須閉合相同asm symbol或精確同體alias，避免另取名字而留下舊UND；這項link要求不追溯改寫R60當時address-only的證據分類。

## 12個RAM目標沿用5個data UND

| numeric target | 既有symbol | addend |
|---|---|---:|
| `2000C790` | `__tsl9_config_records` | 0 |
| `2000BFD0` | `__tsl9_ble_service_state_24` | 0 |
| `2000BFD8` | 同上 | 8 |
| `2000BFE8` | `__tsl9_ble_connections_36` | 0 |
| `2000BECC` | `__tsl9_timer_state` | 16 |
| `2000C91C` | `__tsl9_feature_state_c91c` | 0 |
| `2000C91E` | 同上 | 2 |
| `2000C91F` | 同上 | 3 |
| `2000C920` | 同上 | 4 |
| `2000C924` | 同上 | 8 |
| `2000C92A` | 同上 | 14 |
| `2000C93C` | 同上 | 32 |

這五個base有R60 `platform-c.json` 的實際original-address pair證據，全部addend0，並非從新header／名字猜測：

- C790：`/bridge_frame_bodies/0/pc_relative_pairs/0`，原 `82E8/82EC`。
- BFD0：`/service_event_bodies/1/pc_relative_pairs/2`，原 `10CD8/10CDC`。
- BFE8：`/ble_event_bodies/0/pc_relative_pairs/1`，原 `11890/11894`。
- C91C：`/feature_init_bodies/26/pc_relative_pairs/0`，原 `1837A/1837E`。
- BEBC：`/rf_timer_bodies/2/pc_relative_pairs/3`，原 `93AE/93B2`；新BECC因此為+16。

machine-readable origins在 `/base_origins`，每個target及所有新pair sites在 `/ram_map`。五個data symbols在兩語ELF仍UND。這只證numeric relation，不證struct identity、長度／allocation／physical map，也不把C91C新引用另改成RF-base或配置假RAM。

另有 `10EA2/10EA6→95EC` address pair；R60 native ledger／ELF沒有對應definition。保持單一opaque address UND，未讀內容，不擅自認作callback／function。

## 實際metadata來源及歷史更正

R60 C ELF109680B，SHA `891156d7fc7fd02c2ba071d35092d2bc2e03ba444605ef75fd30b8ec4a0db5d9`；C++109800B，SHA `5e5f1e9db30aafa71651bdc8de1671d1e230a02548b08fad1347a52a0a4e9863`。本包只用既有ET_REL的header／section／symbol／string metadata，沒有text解碼或執行。五份existing native source的實際hash與宣告／alias行號也保留在receipt。

初始max-window inventory已被正式範圍取代：canonical `8516`為4B illegal並跨8518，屬被排除的8386後續IRQ區段，不作本輪body oracle；`17E22`是4B J，故完整末端為17E26；94E6的952A RET須含到952C。首次手算漏j形式tail而推得13edges/69relocs、錯稱9526 callsite的假說已拒絕；最終machine結果是15/71，見 `observation-notes.json`。沒有為修正metadata而改任何native source或oracle。
