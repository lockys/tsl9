# R60 11844 event handler的既有符號／資料引用對照

只讀 canonical `0x11844<=PC<0x12388` 的code operands、R59凍結source宣告與platform ELF metadata。沒有讀新original target bytes／initialized data，沒有讀新callee body、編譯、target執行／模擬、網路、硬體、Git或設定操作。此包不是handler行為測試或實機相容證明。

`map.py` 以固定canonical SHA `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8` 選取915 instructions、2884B連續範圍。保留資料只有addr、size、opcode、jump，不輸出原bytes／ESIL欄位。46個AUIPC與緊接low operand均核base register、PC算術與32bit modulo；共32個不同numeric targets。`mapping-evidence.json` 含逐pair計算、逐site對照、實際input hashes、source行號及兩語既有ELF metadata。

## 直接目標與共用本體

15條external direct JAL涵蓋8個target，全部是4B、`rd=ra`。這不是對下游語義的推論。

| 原target | 既有定義／新link要求 |
|---|---|
| `111D2` | `target_ble_service_events.c` L228的 `tsl9_service_events_dispatch_111d2`，236B、STB_LOCAL/STT_FUNC；需新增strong hidden same-body alias |
| `10C48` | 同檔L76的 `tsl9_service_events_scan_10c48`，182B、STB_LOCAL/STT_FUNC；需新增strong hidden same-body alias |
| `9102` | `target_scheduler_gpio.c` 的 `tsl9_sgpio_register_9102`，300B；既有 `tsl9_internal_scheduler_register_9102` 已global/hidden/FUNC且同section/value/size，直接共用此alias |
| `17DFA`、`10D2E`、`10BDC`、`10CFE`、`8386` | R59 retained native body ledger無這些origin，兩語ELF無對應suffix symbol；R60應新增明確UND，不讀取或猜測實作 |

前兩個private function在R59 C/C++ ELF皆沒有global同section/value/size的alias。新增alias必須保持既有private本體及relocs，只增加STB_GLOBAL、STV_HIDDEN、STT_FUNC，同section/value/size的另一個名字；不能複製code、改private linkage或以空body代替。C的`void(void)`在此只是naked assembler carrier，不能從這個宣告推得原register ABI。

凍結 `target_ble_service_events.c`：31482B，SHA `9c218edf5569fb30ebdcb5af439daf6f3156b4f7c170a6ad6d32c542d2f9b989`；`target_scheduler_gpio.c`：21031B，SHA `602929787807f4ef8ff0535b60768d08c825c436d3a46da736bdc73c159e3a8b`。完整來源定位與宣告／alias行號保留於 `/source_identities`。

## 14個RAM目標可沿用三個既有data UND

| numeric target | 原有symbol | addend |
|---|---|---:|
| `2000BFC4` | `__tsl9_ble_service_state_12` | 0 |
| `2000BFC8` | 同上 | 4 |
| `2000BFCC` | 同上 | 8 |
| `2000BFCE` | 同上 | 10 |
| `2000BFCF` | 同上 | 11 |
| `2000BFD0` | `__tsl9_ble_service_state_24` | 0 |
| `2000BFDC` | 同上 | 12 |
| `2000BFDD` | 同上 | 13 |
| `2000BFDE` | 同上 | 14 |
| `2000BFDF` | 同上 | 15 |
| `2000BFE8` | `__tsl9_ble_connections_36` | 0 |
| `2000BFEA` | 同上 | 2 |
| `2000BFF6` | 同上 | 14 |
| `2000C002` | 同上 | 26 |

這三個base不是從新header或symbol名字猜得。R59 `platform-c.json` 實際保留的original-target pair證據為：

- `/service_event_bodies/2/pc_relative_pairs/0`：body111D2的原HI/LO site `111D2/111D6`，target=`2000BFC4`、symbol=`__tsl9_ble_service_state_12`、addend0。
- `/service_event_bodies/1/pc_relative_pairs/2`：body10C48的原site `10CD8/10CDC`，target=`2000BFD0`、symbol=`__tsl9_ble_service_state_24`、addend0。
- `/services_bodies/0/pc_relative_pairs/1`：body12388的原site `123AC/123B0`，target=`2000BFE8`、symbol=`__tsl9_ble_connections_36`、addend0。

上述ledger的anchor_verified全為真，本包guard其實際檔案SHA，再以每個新target減base驗偏移；machine-readable位置為 `/base_origins` 與 `/ram_mapping`。三個data symbols在兩語ELF仍是UND；不新增RAM配置，不宣稱結構型別、大小或物理layout。符號名的12/24/36也不是新推得的allocation許可。

## 新opaque address引用

17個不同flash numeric operands：`1A240,1A248,1A250,1A264,1A26C,1A278,1A280,1A288,1A298,1A2A0,1A2AC,1A2B4,1A2C0,1A2C4,1A2D0,1A300,1A30C`。只知位址，未讀內容、未推長度、字串／table型別或相鄰同物件關係；應各保留opaque data/address UND。

另有 `94E6` address operand。其在R59 ELF/bodyledger未有對應definition；本包沒有讀該body。僅標示address-only、role unknown，不因位址像code就擅自稱callback或函式，更不實作dummy body。全部18個新opaque地址的pair sites在 `/new_unique_opaque_references`。

## 既有artifact與限度

沒有重編：使用R59 retained ET_REL物件，C 102584B／SHA `0253734fd8037e6f8913ab7bb877df385944b1f5e8853443e163d7aba85d8c67`；C++ 102704B／SHA `3abc096bfa16e669ecc0a800a429f4e4e947cb5cb1066bb1c34b46b5b58f7d18`。只解析ELF header、sections、symbol／string metadata，沒有text disassembly或執行。

「沒有existing definition」僅限這份R59 native ledger／ELF，不是對所有歷史host model、未讀原binary或外部ROM的全域斷言。當前R59 manifest僅做identity metadata guard，未fullhash產品。最後封存後不再改本包。
