# R36：Runtime入口、主迴圈、消費者與初始化次序

本輪真正定義 __tsl9_runtime_entry，重建6個完整C11／C++17 RV32本體，未以dummy入口或一般C ABI取代原暫存器契約。仍無最終linked image或可燒錄BIN。

| 範圍（end exclusive） | 原碼 | 已移植 |
| --- | --- | --- |
| 8FE6..8FF8 | 8條／18B | 16B frame、C.JAL init、JAL main、a0=0及RET |
| 8180..81AA | 15條／42B | 永久16B frame；fresh RAM[0x20000000] opaque call→EXTI→CAN→W32 watchdog0xAAAA→循環 |
| 922E..926E | 19條／64B | 14個原calls，還原RA/SP後JAL x0尾呼179CA；首clock已實作，其餘14實際callee仍extern |
| 18588..18636 | 58條／174B | 所有時鐘來源／PLL分支、fresh MMIO、GP+64 byte table、GP+112先寫再fresh讀與移位 |
| 16D6E..16DAC | 21條／62B | GP+360兩次fresh byte讀；各先清bit再dispatch(1/2)，call後清GP+361／362 |
| 12A68..12B9C | 105條／308B | 全32slot消費、原CSR clear/set、ROM copy、slot清標籤與所有尾端分支 |

總226條／668B。29個直接call／tail含3個2B RV32 C.JAL（8FEA／9246／924C），以及26個4B JAL，含尾呼rd=x0；每筆驗原target／rd／寬度及真實defined或明列undefined symbol。共享CAN pair12A7E／12A82以HI23／LO24及同AUIPC anchor指向 __tsl9_can_rx_slots，與producer一致。其餘非重定位bytes全比對原碼。

Runtime unit兩語各4,224B（1def／23UND／31reloc）；七物件platform為21,980／22,100B（14defs／30UND／165reloc）。原80函式本體及向量另行保存核對。單Runtime module的23項含22個未移植call target及1個slot配置；與既有元件組合後30項為8個layout/data＋22個真正callee。這是展開原入口依賴，不是以綠燈宣稱完成所有初始化或功能。

[基線](source-baseline.json)、[原碼與呼叫規格](native-specs.json)、[staging](verification-staging.json)、[目的目錄收據](destination-verification.json)、[main／consumer獨立契約](independent-main/contract.md)、[init／clock／memory獨立契約](independent-init/README.md)、[原機條件](native-target-status.md)、[C/C++](../../experiments/tsl9-contract-model/src/target_runtime_entry.c)。

## 記憶體與執行界線

原reset拷貝data136B到[0x20004000,0x20004088)，再以8754次W32清BSS[0x20004088,0x2000C950)，涵蓋CAN384B與Timer20B。GP+64 table／GP+112 word在原data範圍。這不證明新版初值／pointer relocation／型別／alias；原data中的address-range命中只能是候選，不能直接當code／ROM pointer。新版完整data／sharedRAM尚未實作。

CAN消費者CSR800是clear0x88後set0x88，沒有保存舊CSR，不得稱恢復原中斷狀態；ROM不返回時tag／prefix不會自動回滾。所有opaque RAM／ROM callbacks、未移植callee與entry return條件保留未知，未賦予成功或null保護。

物理MCU／ROM／IRQ、RAM初始化／生命週期、完整功能／stack、3個C.JAL最終距離與OTA相容性仍未證。固定server V4.1.00不同原機V4.1.60。全程無原碼執行／模擬、硬體、網路或安裝；既有secret字與13E6A body維持排除。

