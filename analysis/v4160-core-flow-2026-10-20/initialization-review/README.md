# ID2966 初始化第一層與16區段原生表示

**已納入全部16個指定callee區段；原生C11／C++17靜態核對通過。** 2594B、845條原指令、16個section-backed FUNC、187筆semantic relocations；standalone恰91個外部UND，沒有提供未知程式或資料。原碼在`native/src/initialization_native.c/.h`，plan在`native/plan.json`，audit在`native/audit.py`。

固定原BIN：`exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。使用既有base8000模型；工具r2的-m本身不是實體mapping證明。全程離線，沒有執行／模擬原始或重建RV32、操作硬體、網路或修改D／父source。

## 17入口的納入／重疊盤點

9250的14個direct target加8180 loop的2個direct target，共16個本支線入口；另17BF6是9250 tail，由另一agent取證，沒有擅自跟入。17個入口均不在上一輪26個file-backed captures內。四處恰接既有終點：18834接clock、9958接handler979E、17002接handler16FB6、12C58接handler12C24，沒有入口重疊。16個新區段彼此互不重疊；8E88末端恰接main9008。

| entry／半開本地extent | bytes | 指令 | direct calls | indirect calls | 外部direct tail義務 |
|---|---:|---:|---:|---:|---|
| `18834..188E2` | 174 | 58 | 0 | 0 | — |
| `9A42..9AD2` | 144 | 46 | 6 | 0 | — |
| `1973C..19764` | 40 | 11 | 0 | 0 | — |
| `9F4C..9F74` | 40 | 15 | 0 | 0 | — |
| `131C2..1330A` | 328 | 93 | 5 | 6 | 0x13108 |
| `8E88..9008` | 384 | 126 | 6 | 20 | — |
| `9B4E..9B8E` | 64 | 23 | 2 | 0 | 0x9af0 |
| `9958..99E8` | 144 | 48 | 1 | 1 | 0x93ee |
| `9F12..9F4C` | 58 | 21 | 3 | 0 | — |
| `12D92..12E54` | 194 | 62 | 4 | 2 | — |
| `14C8A..14CC8` | 62 | 22 | 0 | 1 | — |
| `154A6..1552A` | 132 | 37 | 26 | 1 | 0x18604 |
| `17040..171BA` | 378 | 126 | 13 | 3 | — |
| `173A2..173EE` | 76 | 29 | 0 | 2 | 0x17344 |
| `17002..17040` | 62 | 21 | 2 | 0 | — |
| `12C58..12D92` | 314 | 107 | 9 | 2 | — |

## CFG證據與native邊界

由原bits決定2／4B指令寬度並解branch／jump immediate，逐指令用r2 pDj核對bytes及反組譯。每個入口有限worklist追本地branch與fallthrough；call只保留「callee若正常返回」的continuation，不追callee。16份結果均沒有指令數／地址budget截斷，且各extent內每個byte都有可達instruction，沒有把空洞或bounded反組譯窗口誤當本體。

遠端direct transfer依既有entry身分或原frame還原後的JAL x0保留為外部tail義務，沒有宣稱整個跨地址語意閉合；它們仍可屬共同epilogue／其他callee，ABI未證。Indirect call／tail target未解不妨礙保留原caller指令，但不證明callee返回、callee效果或真正執行成功。

18834的第一RET在18876，後面18878..188E2有多條原branch可達；12C58的第一RET在12D0C，後面到12D92仍有路徑；12D92的RET12E4A後仍有可達跳轉直到12E54。這些後段全部保留，不能按first RET截斷。

本地FUNC extent只表示已取證的連續原指令captured storage，不代表已恢復原始高階函式型別、可攜C ABI或硬體IRQ ABI。

## 原指令支持的功能描述

- `18834`：讀40021004／40023800狀態與GP+64有限表，數值計算後寫GP+108；無call，不能由常數猜SDK／物理頻率。
- `9A42`：六次direct calls、CSR800位元操作、E000E區域stores；callee語意與實體中斷控制器未證。
- `1973C`：GP+108值DIVU 8000000，低8bit寫GP+382，乘1000低16bit寫GP+380；無call。
- `9F4C`：40003000/4/8的固定值寫入序列；外設身分／時序未證。
- `131C2`：多個PCREL RAM地址、六次ROM-slot間接call及direct calls；13108 tail保留為外部。
- `8E88`：長呼叫序列，20次間接call、6direct calls、GP／PCREL引用與opaque地址參數；不能只憑pointer表命名BLE功能。
- `9B4E`：GP內容條件、PCREL9AD2地址、兩direct calls，tail9AF0未供應。
- `9958`：PCREL B E B C資料base、ROM-slot call、MMIO序列，tail93EE可由父已捕獲本體解析。
- `9F12`：三次direct calls與GP+A9讀取；callee高階角色未知。
- `12D92`：C038／C1B8資料base、兩ROM-slot calls、四direct calls；firstRET後可達路徑保留。
- `14C8A`：C794資料base傳ROM-slot call，之後半字／byte固定stores；不猜record型別。
- `154A6`：GP+352資料地址、ROM-slot call、26direct calls及tail18604；只盤點一層，不擴成遞迴closure。
- `17040`：PCREL16F00地址、三間接call、13direct calls與多組MMIO；不猜硬體模組名稱。
- `173A2`：GP+364資料、ROM slots40048/40080、PCREL172B6地址及條件tail17344。
- `17002`：GP+360/361/362 byte條件與兩次16B0A call；來源偏移不等於已恢復型別。
- `12C58`：C038資料base的條件掃描、9direct calls及2indirect calls，firstRET後仍有可達分支。

所有exact source PC／raw bytes／direct target／return／tail及PCREL／GP地址在`entry-<VA>.json`；每筆指令與可重做r2命令亦保存。`provenance.json`提供保守的ROM slot／MMIO來源切片：跨branch join、未知運算與caller-clobbered值保持unknown；跨先前callee使用saved register的來源明列「callee保持該register」條件，不把未知ROM ABI假定成已驗證。沒有對記憶體或MMIO執行讀寫。

## Relocation與未供應的依賴

129條direct control指令各有semantic relocation，29組PCREL各有HI20與own-anchor LO12_I，共187筆。所有AUIPC都配上相鄰low：24 ADDI、5 load；沒有未配對AUIPC或此模組的LO12_S。原GP-relative displacements及absolute MMIO／ROM LUI operands保持bits，固定GP20004000契約保留，不能據此任意重定位。

91個unique外部UND包含66個direct-code入口與25個PCREL地址；這是standalone模組引用數，不是整份firmware剩餘gap總數。

- Direct code refs採`__tsl9v4160_call_<VA>`；其中93EE已有父工程真provider，其餘仍需另追，不遞迴生成。
- RAM PCREL採`__tsl9v4160_data_<VA>`與`data_address...` role。Standalone不供storage／value／語意extent；父只能在既有carrier範圍另證section-relative NOTYPE/size0 view，不能以ABS數字當資料provider。
- Flash PCREL採`__tsl9v4160_address_<VA>` opaque UND，明示code-or-data semantics unknown。材料化地址和direct code entry分開，不因數值落在code範圍就猜型別或body。
- 模組內已捕獲的目標用真FUNC或local instruction label，不重複配置。ROM function-pointer slot只是數值讀取來源；slot contents、callee body、ROM版本／ABI與讀寫extent保持unknown。

Native header沒有未證C-callable prototypes；沒有新RAM、initializer或假provider。

## 真實編譯與反例

執行`native/audit.py`以本機Android NDK27 clang／lld建立獨立唯一build目錄。C11與C++17 ET_REL各2594B原code、16真FUNC／16allocated sections，187exact relocations與91UND；兩語言物件逐byte相同。Strict final link精確因這91項拒絕且無strict ELF。

數值`ADDRESS-WITNESS-ONLY.elf`把91外部名稱綁到原始數字，只用於核2594B在原VA逐byte相同；不提供那些code/data bodies。兩語言witness亦逐byte相同，既有16真FUNC仍為section-backed。此夾具不是韌體、可執行／燒錄產物，沒有BIN。

三個真ELF反例均被拒絕：破壞18834 firstRET後的冷尾byte、移除15526的tail-transfer relocation、將PCREL low I改為S。不是只在dict裡寫rejected。

## 封存／重做索引

| 檔案 | SHA256 |
|---|---|
| inventory.json／CFG_review_sha256 | `4a458eeadac20584e44d6c9d456940b4c95d787cfb0641b99799a094bb58cdbb` |
| native/plan.json | `0228b7ba888eb7c8bcf80cd03c87f395ee7e05deec3e801d493fe94109168e99` |
| initialization_native.c | `2c3b9cd2c5bcc025c8165942bc8d498d7107624eaa4f7640f91baff1780ff54e` |
| initialization_native.h | `78d1a3d65de6e02e75d2c63d8d5a17e50134a9e4dda870175d83dbbb48319d09` |
| C/C++ object | `33792a58c9ae5fb36b1658375217511a4cae73a87733b432e79eb8d4a69a27c4` |
| C/C++ numeric witness | `637fc2dfd9a60d7fb31f588528496082f9430530c60301fc6c684fbba1cbec1b` |
| latest-verification.json | `0906c75f38c119f3a3dc80182d6a897a31cf341cf46fe8ee5f0d819bb4bd39cb` |

成功收據：`native/build/ac35a86ecb134f6ca770e894e89469c6/verification.json`；native/latest-verification.json保存相同內容。所有source/tool/parser hashes與commands/log hashes在收據。

重做順序：`inspect.py` → `provenance.py` → `generate-native.py` → `native/audit.py`。前者僅讀固定W快照，audit可用`--firmware`指定同hash檔案；歷史腳本預設路徑不宣稱搬移後自動可用。父整合另由第三agent獨立審閱，不把本producer audit稱作獨立整合review。

仍未證：所有未知direct/tail bodies、動態ROM／callback targets、data／initializer的語意型別及runtime內容、IRQ ABI、實體MCU／RAM／stack／MMIO、BOOT/root、ID2966硬體適用性、完整firmware及OTA。target_ready／ota_verified維持false。
