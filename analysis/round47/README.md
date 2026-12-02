# R47：CAN 路由與兩條濾波器鏈的 C／C++ 原生重建

原1290A未解析入口已接到5函式／254指令／730B的真實實作，整合為18物件RV32執行層。C11／C++17編譯與原指令、重定位核對均通過；函式用明確RV32組語保留寄存器契約。仍無原機可啟動或BLE OTA可燒錄BIN。

## 證據與完整範圍

[程式](../../experiments/tsl9-contract-model/src/target_can_filters.c)、[介面](../../experiments/tsl9-contract-model/src/target_can_filters.h)、[unit verifier](../../experiments/tsl9-contract-model/verify-target-can-filters-native.ps1)、[native-specs](native-specs.json)。

| 原範圍（右端不含） | 原指令角色 | 指令／bytes |
| --- | --- | --- |
| 12780..12820 | ROM clear/copy、14-bank descriptor loop | 60／160 |
| 1290A..1291C | channel0／非0路由與兩個tail | 7／18 |
| 165CC..1660A | stack halfword查表、GP363與ROM tail | 22／62 |
| 16A38..16B20 | rawchannel gate、copy cap、六條SPI filter寫入 | 86／232 |
| 188F6..189F8 | CAN filter MMIO，含後段所有內部分支 | 79／258 |

固定Runtime 76800B/base8000、SHA32639d7d…e0f60bcc；BOOT與canonical hash保持原值。五範圍fresh r2、canonical及raw bytes逐條一致，未以鄰接prologue把165CC漏掉，亦未把16B1E或189AE後內部分支切成新函式。敏感與opaque callback body未納入此輪讀取。

## 已確認的原指令契約

- 1290A只測raw channel是否為0；0將原source/count改到12780兩參數位置，其他值加a3=0 tail16A38。不是先限1／2。
- 12780 frame176B；向fresh ROM40048傳scratch=sp32、fill0、長度112，再向fresh ROM4004C傳原source及unsigned rawlength上限112的copy長度。不能把呼叫參數當作ROM已成功清零／複製的實測。
- 14次迴圈讀scratch四個fresh LHU，左移5後以SH截16，等效僅原halfword低11位進descriptor。descriptor=sp12..31共20B，每次先SW0到D8..11、SBbank到D10、SW0到D12..15、SB1到D11，再四SH D0/2/4/6、SW1到D16。完整20B有本體明確定義，D8=0、D12=0；不得套用額外ID sentinel。
- 188F6全程不改a0；本體完成時仍是原descriptor pointer。12780最後一次a0為sp12，還原sp後屬已離開frame的舊位址，不能把它包成可用typed pointer或成功碼。
- 188F6先fresh讀40006600並設bit0，再fresh讀4000661C清對應bank enable。SLL mask只用bank低5位，filter資料位址則使用完整u8 bank乘8，不加入bank<=13限制。
- D12 byte=0／1各走不同scale與資料拼法；其他值跳過scale/data，仍走mode/FIFO/enable。D11 byte0清mode、其他非0設mode；D8 LHU0清FIFO、1設FIFO、其他值不改。D16 LW只有exact1重啟bank；最後fresh讀40006600清bit0。每次MMIO讀取與store次序原樣保留，未合併reads。
- 16A38 gate是((rawchannel-1)&255)<=1，但s0保留full raw32；raw257亦通過。cap比較也用完整unsigned原長度，raw256會選12，不能先截8位後變0。呼叫ROM40048／4004C後六次fresh LHU，各&7FF；packet byte0=id>>3、byte1=low8(id<<5)、halfword2=0，共4B明確寫入。lookup每次SW/SH重寫六個選用byte00／04／08／10／14／18，SP18/19未寫但不選取。
- 165CC只寫自己frame內SP8..13，計算lookup=SP+8+wrap32(rawchannel<<1)，其中SP14..15未初始化，且未限制查表索引。這是靜態位址／初始化事實，沒有執行來觀察讀越界。GP363每次fresh讀；原a1為0時tail ROM4005C，a2維持live；非0時a2=1600 tail ROM4022C。不能兩支都設a2或改為固定成功回傳。
- 16A38兩次wait回傳不作分支；最終返回保留165CC provider實際a0。SPI內部原timeout／等待與ROM callee-saved契約仍未綁實體硬體。傳參、位址與計算式不證明實際毫秒、bus種類／速率或硬體動作成功。

## 重定位、共用與保存

9條4B直接JAL＝7rd1／2rd0 tail，無PC pair、無新allocated data／RO。逐筆解原立即數目標，核rd、寬度、opcode/register bits、R_RISCV_JAL、addend0及實際defined或UND符號。

[TX程式](../../experiments/tsl9-contract-model/src/target_can_transmit.c)新增3個GLOBAL／HIDDEN／STT_FUNC alias，各與原16652（96B）、16750（84B）、167A4（76B）同section/value/size，沒有複製本體。原12B3C／12B56到1290A兩邊已真defined。35UND＝21layout/data＋6directcallee＋8callback-address refs，不是剩餘功能數。

兩語新unit2824B SHAa38977a9…0eeae46，1public／3UND／9reloc。18物件platform C60524B SHAe6419ede…faee2323、C++60644B SHA f10f25a9…c90e92c9，38public＋13hidden／35UND／481reloc。187physical／200FUNCnames，保留舊182physical／192names與10alias全部body與type/bind/visibility/size。十七個舊raw中十六SHA相同，只有TX因3alias改容器；所有舊重定位／353B RO／向量82words與62pointerreloc／MEPC契約另證保存。

## 實際驗證與界限

[staging](verification-staging.json)、[父方native audit](parent-staged-native-audit.json)、[目的地驗證](destination-verification.json)、[CAN獨立審查](independent-can-filters/final-audit.json)、[SPI獨立審查](independent-spi-filters/final-audit.json)。

- 新unit C／C++真RED各exit1／5body fail；GREEN各exit0，5body與9reloc全符。
- TX missing-alias RED兩語均exit1，只缺3新alias，舊17body仍PASS；GREEN兩語exit0、5alias全符。四runs另有68個舊body核對。
- 主362checks為兩語unit各5、兩語platform各176（173grouped bodies＋2IRQ＋1image-entry）。另有兩份13B廣告readonly data核對；不是整BIN覆蓋率。
- 父方獨立ELF auditor六個staging green物件首次通過；平台前後全部原body與metadata保存。兩份worker分開重編譯、核原raw及callee契約，seal僅在實際產品複製後。

以上皆離線static／host checker／cross compilation／ET_REL，不是原或重建target執行、模擬或原機驗證。沒有網路、BLE、CAN、UART、SPI或Flash動作。完整替代／混合下層尚未選定，原機MCU／PCB、ROM／RAM／GP／stack／IRQ、V4.1.60差異、完整功能、final ET_EXEC／短跳距離／映像metadata與checksum／BOOT及BLE OTA相容性仍未證；不能將ET_REL刷入原機。
