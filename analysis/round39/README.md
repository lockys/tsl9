# R39：設定初始化與持久化控制

固定 Runtime V4.1.00 SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`。10個完整 C11／C++17 原生本體171指令456B；以可讀 inline assembly 保留 register side effects，不執行／模擬原碼或任何target。935C僅列外部callee，不讀其身分資料下游。這些來源不是可燒錄映像。

| 原範圍 | 已確認效果 | 覆蓋 |
| --- | --- | --- |
| 9E2C..9E66 | GP+177清零；讀取wrapper、兩byte gate、可選persist；最後call935C | 21指令／58B |
| 14A54..14A92 | RAM PCpair→ROM40048，之後兩SH -2、四SB zero；frame16 | 22指令／62B |
| 9D76..9D9E | SP-272／RA268，ROM4004C a2=8→SP；writer target08077B00／a1=SP | 15指令／40B |
| 9D9E..9DC0 | SP-32／RA28，ROM4004C a2=8→SP；LW兩word回a0/a1 | 14指令／34B |
| 9B6C..9BAC | CSR800 clear0x88→5helper→set0x88，未保存原state；frame32 | 23指令／64B |
| 18BE4..18BEC | SW32 status register | 3指令／8B |
| 18BEC..18C0A | 四筆key-register SW32，先後次序原樣 | 10指令／30B |
| 18C0A..18C18 | fresh control LW／OR bit15／SW | 6指令／14B |
| 18C18..18C46 | destination AND~255、控制／address／start寫入、status bit0輪詢、清bit17 | 19指令／46B |
| 18C46..18CAA | destination AND~255、status poll、前向64word處理／每word poll、commit／最後poll、清bit16 | 38指令／100B |

[完整指令與連結規格](native-specs.json)、[來源](../../experiments/tsl9-contract-model/src/target_config_storage.c)、[storage獨立審查](independent-storage/contract.md)、[config獨立審查](independent-config/README.md)。靜態位址及候選控制語義不證明實體MCU／Flash種類；沒有進入18CAA之後身分資料函式。

五個poll相位均保留fresh讀取，無timeout／error分支：erase bit0；program先bit0，再bit1，迴圈每word bit1，最後bit0。program的offset不是額外設zero，而是初bit1 poll退出後a5=0；每word poll用a3，不覆蓋a5，offset0..252後變256。每次live來源LW→destination SW→poll，沒有snapshot或memmove改寫；來源加法保留RV32 wrap／alias。控制清除只改erase bit17／program bit16，保留其他bits。wrapper最後a0仍是對齊頁base，不捏造成功scalar。

9D76只對opaque ROM4004C設a2=8，ROM返回後沒有重設a2；writer實際只見a0=08077B00／a1=SP，不把8當writer長度。底層讀64word並寫256B是已確認指令；ROM copy參數單位、其餘stack來源初始化及Flash bank/address alias尚未證實。不能宣稱8-byte copy或以補zero猜測修復。原保存wrapper使用272B frame、RA268，load使用32B frame；ROM本身stack需求未知。

9E2C先SW a0到SP+8，LBU SP+9，再SW a1到SP+12，兩gate為byte9==16及byte12==0。可選改byte9／byte12後persist；兩路最後935C前沒有新arg setup。935C是顯式未知，沒有用host model／dummy替代，亦不展開其身分資料鏈。

14A5E/14A62是HI23／LO24，原位置2000C790，本地觀察窗口至C79A；原BSS涵蓋只是coverage。ROM40048帶a0=window／a1=0／a2=10，行為／單位仍opaque；呼叫後本地寫offset2及6的SH -2與offset4/5/8/9的SB zero。offset0/1沒有本地writes，不能據此聲稱為0或自行分配具體record型別。

真正RED兩語各10個body mismatch、actualexit1，保留[凍結來源](red-snapshot/src/target_config_storage.c)及[C](red-c.json)／[C++](red-cpp.json)。GREEN unit兩語各3388B、SHA256 `bea542091536b49b29050806740331245c0be01bfc8f1521f7451ca3e0b342a3`；2public／2UND／11reloc。10body非relocation bytes全相同；9directcalls另驗6個4B JAL與3個2B C.JAL，935C保持undefined，其餘連真正helper；1個PCpair原target／RAM UND／anchor另驗。

十物件platform C／C++28256／28376B，21public／26UND／192reloc、無 writable allocated section；原100函式literal和328B向量／62target map另證保留。26UND=10layout/data＋16directcallee，不是遞迴剩餘工作量。218 body checks是兩語各10unit＋99platform，非原BIN覆蓋率。[staging](verification-staging.json)與[目的地](destination-verification.json)保留實測身份。

原機MCU、ROM／IRQ ABI、RAM及完整stack初始化、Flash映射與頁面／buffer契約、所有功能、final link／compressed-call range、OTA封裝及原機驗證仍未完成，詳見[原機條件](native-target-status.md)。來源不是原機V4.1.60 dump。沒有實際擦寫、原碼／target執行或模擬、網路、BLE／CAN／UART／硬體活動。
