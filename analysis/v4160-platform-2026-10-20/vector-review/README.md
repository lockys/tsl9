# ID2966 vector／IRQ獨立靜態複核

固定來源為76800B的ID2966 BIN，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。本輪只讀原BIN及現有startup source，沒有修改D工程、編譯、執行／模擬RV32、操作硬體或連線。`review-vectors.py`以原始instruction bits做有限CFG追蹤，另以現有r2只讀disassembly逐指令核byte與長度；未使用r2自動函式大小或官方IRQ模板判定邊界。

## 表的可證範圍

reset原指令`0x18710/0x18714`的AUIPC／ADDI數值運算得到`0x8038`，接著OR3並寫`mtvec`，因此觀察到的設定值為`0x803B`。這證明原指令的數值地址期望，尚不證明實體平台mode3的dispatch語意。

從原offset`0x38`逐word讀取：最後非零word是slot69，VA`0x814C`，值`0x186A8`；這之前為70words／280B。`0x8150..0x8180`是12words／48B零，`0x8180`開始可辨識RV32C函式prologue。完整`0x8038..0x8180`因此可以保留為**82words／328B的有限captured view**，其中62非零、20零，但不能由零尾判定真正table恰為70或82 entries：零尾可能是保留entries、對齊或其他零載體，也沒有發現原指令提供table count。

故`logical_table_size_proved=false`、`logical_IRQ_count_proved=false`。JSON保留全部82個word的原VA、offset、raw bytes、分類與重定位plan；沒有猜測IRQ名稱。slot0指`0x8000`，其原始JAL x0再跳至既有reset入口`0x186AA`。

## 每類入口與return邊界

`0x18638..0x186AA`是57個**各自指向自身**的2B `C.J`，並非57個跳向共同default handler的指令。向量中51個slots各指其中一個loop；另6個實體loop未被此view引用：`18666,1866C,18678,18690,1869C,1869E`。它們仍屬原始114B pool，不因沒有vector引用就可刪除。

| 原入口／範圍 | bytes | 已觀察邊界 |
|---|---:|---|
| `18734..18738` | 4 | 獨立MRET，位於reset最後JAL x0→ROM之後；不擴入現有138B reset；incoming來源未證 |
| `18738..1873C` | 4 | slot2的MRET |
| `1873C..1873E` | 2 | slot3的C.J self，無正常return |
| `1873E..1874A` | 12 | slot63的RAM4 callback wrapper，含`18746` MRET |
| `8448..8496` | 78 | slots5／8共用context-restore入口；MRET於`8492` |
| `8498..851E` | 134 | slot64，128B frame保存／callback／恢復；MRET於`851A` |
| `979E..9958` | 442 | slot45；共享return MRET於`9802`，後方仍有可達分支body |
| `12C24..12C58` | 52 | slot36；兩條路分別MRET於`12C50`與`12C54` |
| `16FB6..17002` | 76 | slot39；MRET於`16FFE` |
| `19BD4..19BF0` | 28 | slot57；MRET於`19BEC` |

不能在遇到第一個MRET時就截斷函式：`979E`與`12C24`都會因此漏掉有原始branch引用的bytes。六個handler的本地CFG均沒有extent內holes、未解direct outgoing edge或無效instruction；call的實作與是否返回並未因此獲證。JSON列出所有direct／indirect calls及其return地址，父工程仍須供應被呼叫函式或保持UND。

RAM4 wrapper原bytes為`b7070020 dc43 8297 73002030`：LUI a5形成`0x20000000`，C.LW從`[0x20000004]`取callback，**halfword0x9782是C.JALR a5**，在`0x18744`寫RA=`0x18746`，callback正常RET後再執行MRET。它不是C.JR tail jump。RAM pointer內容、callback body與中斷前後暫存器契約都未取得。

`8448`會從既有frame的`0(sp)`恢復MEPC及其他暫存器；`8498`的本地prologue沒有相同MEPC存入步驟，兩個入口不能僅因都MRET就合併成通用C interrupt函式。實際硬體的stack／CSR／IRQ entry ABI仍需獨立證據。

## 重定位plan與封存

62個非零table words各需要`R_RISCV_32`至對應code symbol／pool offset，20個零word逐byte保留。slots5與8共用同一個8448 symbol，57個loop僅配置一次，table對各loop使用不同addend。尚未實作的六個handler與image-entry保持明示external義務；不可用dummy handler或猜測SDK命名補齊。

RAM4 wrapper若需符號化：可在4B LUI用`R_RISCV_HI20`綁對齊的address-only page base `0x20000000`，保留2B C.LW的固定offset4，並assert base低12bit為零。**不得將32bit `R_RISCV_LO12_I`套到此16bit C.LW**。這只保存既有數值地址關係，不供應RAM內容或證明可任意改page。

`vector-review.json`含原table、57loops、4個local stub及6個handler的完整captured bytes/hash、逐slot plan、獨立CFG與disassembler工具hash。這是靜態入口研究，並未完成IRQ ABI、dispatch extent、MCU／RAM／stack、resident ROM、整體依賴或OTA驗證。`IRQ_ABI_proved=false`、`target_ready=false`、`ota_verified=false`。
