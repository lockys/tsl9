# R62 兩個已選依賴的operand／既有符號mapping

本包只讀immutable canonical的已授權code operands，以及R61既有reconstructed source宣告與ELF metadata。沒有讀raw firmware、initialized／referenced data、其他新original callee body；沒有編譯、target執行／模擬、網路、硬體、Git／設定／記憶或產品／stage修改。父方獨立處理raw與CFG，本包不冒認該producer。

## 正式範圍

| 半開區間 | instructions | byte extent |
|---|---:|---:|
| `17A22..17A84` | 29 | 98 |
| `95EC..9636` | 24 | 74 |

合計53instructions／172B。mapper核每段addr+size的連續性，只保留addr／size／opcode／jump，不輸出canonical bytes／ESIL。初始max windows含鄰接函式，已被父方正式範圍取代；沒有把`fcn_addr=0`當成函式邊界證明。

對R61 retained native body ledger做半開區間intersection檢查，兩段均沒有交集，因此沒有在既有native function內重複port。但這項metadata negative不等於原binary CFG邊界證明。

## 三條直接轉移全部能共用既有本體

| site／width／rd | target | R61實際symbol／link要求 |
|---|---|---|
| `17A7A`／4B／ra | `12864` | `tsl9_runtime_unported_12864`，86B、GLOBAL/FUNC、defined，直接引用；不需新alias |
| `95F2`／2B／ra | `93EE` | `tsl9_internal_timer_prepare_93ee`，既有GLOBAL/HIDDEN/FUNC，同private `tsl9_timer_prepare_93ee` 的section/value/size，68B |
| `962E`／2B／x0 | `9388` | `tsl9_internal_timer_start_9388`，既有GLOBAL/HIDDEN/FUNC，同private `tsl9_timer_start_9388` 的section/value/size，68B；保持tail |

兩個壓縮轉移需要真2B/type45；不能把962E tail改成call或讓assembler擴成4B。12864為4B/type17。沒有self-address pair、自遞迴或尚未重建的直接callee。本包只證link重用，不因`void(void)`的assembler carrier推得原register ABI／callee成功。

12864的來源為 `target_can_transmit.c`；timer aliases的來源為 `target_rf_timer.c`。實際source size/SHA、宣告／alias行號與兩語ELF證據完整保留在 `mapping-evidence.json` 的 `/source_identities`、`/ELF_metadata`。

## 兩個PC相對引用沿用既有data UND

| 新pair | 原numeric target | 既有symbol與addend | HI／LO型別 |
|---|---|---|---|
| `17A32/17A36` | `2000C91C` | `__tsl9_feature_state_c91c+0` | HI23／LO24（ADDI，I form） |
| `95F4/95F8` | `2000BECC` | `__tsl9_timer_state+16` | HI23／LO25（SW，S form） |

實際base origins來自R61 `platform-c.json` 保留的original-target ledger，非新header或名字猜測：

- C91C base：`/feature_init_bodies/26/pc_relative_pairs/0`，原 `1837A/1837E`→C91C，symbol=`__tsl9_feature_state_c91c`，addend0。
- BEBC base：`/rf_timer_bodies/2/pc_relative_pairs/3`，原 `93AE/93B2`→BEBC，symbol=`__tsl9_timer_state`，addend0；新BECC因此是+16。

mapper依實際ledger選取anchor_verified證據並保存JSONpointer；若未來ledger序列改變，以receipt `/data_reuse/*/origin` 的實際path／pointer為準。兩個data symbols在C/C++ ELF仍UND；沒有新data symbol、配置或struct／physical RAM假設。

3 direct relocs＋2組HI/LO＝預期7 relocations（2×type45、1×type17、2×HI23、1×LO24、1×LO25）。這是operand導出的link契約預期，不是本包編譯結果。

## 保留舊root的exact link名字

R61已引用的新root名字分別是 `tsl9_runtime_unported_17a22` 與 `tsl9_event_reference_95ec`，在兩語ELF都是GLOBAL/NOTYPE/UND。新code body須定義相同asm symbol或精確同體alias，避免另造名字留下舊UND。95EC在先前僅被證實為address reference；此輪獨立admitted code scope可以新增entry證據，但不能回頭改寫先前的分類或擴讀相鄰callbacks。

## 身分與限度

R61 C ELF114872B／SHA `ae44a9bae051759284e228df00409c4d96e35d291a28a252ccbbcc1b44a54b71`；C++114992B／SHA `f32f8661af36edab61f031acb2f5e63e0b5ffafa30b2945036759c665ca739df`。只解析既有ELF的header／section／symbol／string metadata，未decode text或執行。

Parent提供的immutable R61基線為343files／237inputs，manifest `6c2b06cbd1e515a15926b8d35a593b5f214748eb1eb0757f87646fe014191880`、verification `bf8499b8b47d0981f514db5f200e10ec60c554eafd12f7889baf594b3e587d05`。本包未讀取destination或fullhash產品，不把這份metadata mapping當作新firmware已連結、啟動、OTA或實機成功。
