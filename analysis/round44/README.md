# R44：CAN 發送與 SPI 相依鏈的 C／C++ 原生重建

新增17個完整本體，616指令／1728B，接到十五物件RV32執行層。C11及C++17均可編譯，函式以明確RV32組語保存原指令契約；這是ET_REL靜態重建，尚無可啟動或可由原藍牙OTA燒入硬體的BIN。

## 固定來源與範圍

[程式](../../experiments/tsl9-contract-model/src/target_can_transmit.c)、[介面](../../experiments/tsl9-contract-model/src/target_can_transmit.h)、[unit verifier](../../experiments/tsl9-contract-model/verify-target-can-transmit-native.ps1)、[native-specs](native-specs.json)。

| 原始範圍（右端不含） | 角色 | bytes |
| --- | --- | --- |
| 8202..8214／8214..823E | gate reset／gate | 18／42 |
| 8518..85C0 | memset相依helper | 168 |
| C544..C612／C612..C634／C634..C646 | 狀態套用／接收／清除 | 206／34／18 |
| 12864..128BA | CAN發送入口 | 86 |
| 1660A..16652／16652..166B2 | SPI byte／write | 72／96 |
| 166B2..16708／16708..16750 | modify／read | 86／72 |
| 16750..167A4／167A4..167F0 | wait／write register | 84／76 |
| 167F0..1687E／1687E..168C4 | capture／receive task | 142／70 |
| 168F0..169E6 | SPI transmit | 246 |
| 189F8..18ACC | CAN mailbox helper | 212 |

16750為獨立32B stack-frame入口，1674E已RET；不能把16708..167A4合成一函式。8518的第一個2B li t1,15（3d43）原被canonical8516的4B illegal誤吞，fresh靜態pDj取得55指令／168B且851A後與canonical相同；canonical封存未改。邊界修正後17函式總bytes與616指令不變。128BA、168C4及1524E initializer沒有擴入本輪。

## 已確認指令契約

- C612向ROM4004C傳入copy operand7，目的GP+220／原2000C28C；C634向ROM40048傳入zero operand7。C544的LW scratch+4含第八byte，但相關計算只使用低15bits；保留實際word read。byte7 bit7重新讀取，低8bit回繞發生在cap100之前，不合併fresh讀取。
- 12864先呼叫8214 gate，之後才讀record+11決定SPI分支。直接CAN路徑以record+2的raw8bit長度複製到stack descriptor payload+11，沒有caller clamp8。SH desc+8→SW desc+0→SB desc+10的順序與其他stack未初始化byte均保存。
- 189F8以三次fresh控制器status讀取依序選mailbox0／1／2，否則返回4。保留MMIO RMW順序，DLC只&15，不是clamp8；實際固定讀八個payload bytes，讀取順序12、11、13、14再16、15、17、18。這些不等於實體TX成功。
- 1660A的16-bit TX／RX status poll各最多255次；timeout返回0與正常byte0本身無法區分，不推定物理時間單位。
- 16750以wrap32(now-baseline)的unsigned差值>5為失敗，<=5時經16708讀status。每輪fresh clock。clock若停滯，外層可無界等待；不能稱為5毫秒timeout。
- 168F0初始fresh len<=8 gate通過後，先以保存的初始長度ROM copy到SP21。跨多次external calls後，16988再次fresh讀record+2，burst長度=(freshlen+5)&255，未見重新檢查。只有長度不變時可推得13B SP16..28；不能從初始gate推定後次讀取有同一上限，也不能宣稱已實測overread。
- 8518中8548與85A6的AUIPC t0,0為local computed-store算術，保留0x297原word，沒有HI／LO relocation；jr10(a3)與jalr-88(a3)依原rd0／rd1與位元實作。
- 81B0完整本體為26B：fresh ROM4007C→wrap32(result*10)→SRLI4。6B僅是LUI／LW開頭，不是完整函式，也沒有物理時間單位證明。

以上為固定原指令、caller operand及資料流事實。ROM／SDK宣告只有條件性參考，尚未綁定實體resident ROM版本或驗證callee效果。

## 重定位、共用本體與資料

35直接邊＝34條4B JAL＋C632的2B C.J rd0→C544；一組C628／C62C HI20／LO12_I pair指向獨立UND __tsl9_can_status_record（原2000C28C、addend0），總37relocs。逐項比對原目標、rd、寬度、型別、register／opcode bits、addend及LO anchor；local AUIPC0沒有錯用mask。

原[周邊程式](../../experiments/tsl9-contract-model/src/target_peripherals.c)只新增兩個GLOBAL／HIDDEN STT_FUNC alias，與舊81B0的26B、129D8的92B各同section／value／size，沒有額外code。舊三alias維持不變。

CAN slots原2000C034的nominal32×12B範圍為384B；新record2000C28C距基址600B，不能直接alias成slot。原caller的unbounded DLC copy也不構成擴大slot宣告的證據。沒有新RAM／RO配置或猜測struct／表長。36UND分類為19layout/data＋12directcallee＋5候選callback-address refs，不等於剩餘功能數。

## 實際靜態驗證

[staging](verification-staging.json)、[目的地驗證](destination-verification.json)、[CAN／狀態獨立審查](independent-transmit-front/final-audit.json)、[SPI獨立審查](independent-spi-flow/final-audit.json)。

- 新unit兩語真RED exit1，各17body mismatch；GREEN各6496B，SHA256 6dc6b607fed7c2720cfce66fd52d0c109295ba46e8cd0e5703eece9b53a894e2；4public／3UND／37reloc，17body通過。
- alias unit兩語真RED exit1，原六個body皆通過、只缺兩alias；GREEN各4240B，SHA256 7be98d307ac75184a0ac271b54aeb42de345d94e6a0c9a750f313876d536c432。額外12個舊body checks。
- 十五物件platform C51104B SHA256 53f2cbc37ac90ce1255eb1e865849b4c2d9dfeefcaa4bd044d6bcd3c663dc81a；C++51224B SHA256 62d2384df58c1ef45bd3932dc0f95bbb28f364b5a4351c7e6a5f496823a2acab。32public＋5hidden／36UND／404reloc。
- 關閉8202、C612、12864、1687E四個原callee；舊incoming reloc解析到真正本體。原146physical／149FUNCnames literal保存，新總163physical／168FUNCnames。十四個舊raw中十三SHA相同，peripherals僅alias改容器hash，其原六body／重定位／資料另證保存。vector82word／62refs、MEPC及全部353B allocated readonly data保存。
- staging四組主native、目的地五組（含integrity）各338個body checks與兩個AD readonly checks；另有上述12alias checks。這些描述本輪cohort，不能相加為整個BIN覆蓋率。
- [整合診斷](platform-definition-diagnostic.json)保留兩語actual exit1：新17body與重定位通過，只有舊entry／queue四個callee的expected defined flags過時。更新metadata以反映真正定義，未改本體、目標oracle或relocation mask。

固定Runtime76800B SHA256 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc；BOOT12288B SHA256 650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb。新C source SHA256 4e97772c41ccf97b673e432fefcceec60b989072fc712b9f4a070f46992ba06c。原輸入不變；覆寫產品檔保留八份備份，歷次封存不改。

[原機必要條件](native-target-status.md)仍缺實體MCU／PCB、ROM／RAM／IRQ／stack ABI、final link／layout、V4.1.60差異、完整依賴及BLE OTA。僅本機編譯與靜態核對，沒有原或重建target執行／模擬、網路、敏感身分資料、BLE／CAN／UART／Flash或硬體操作。
