# R46：Timer 排程與 RF 初始化的 C／C++ 原生重建

補齊9432、9936及17176三個真callee與完整相依鏈，12函式／325指令／932B，整合至17物件RV32執行層。C11／C++17均編譯及靜態核對通過，函式以明確RV32組語保存原契約；沒有可在原硬體啟動或由BLE OTA燒入的BIN。

## 來源與完整函式範圍

[程式](../../experiments/tsl9-contract-model/src/target_rf_timer.c)、[介面](../../experiments/tsl9-contract-model/src/target_rf_timer.h)、[unit verifier](../../experiments/tsl9-contract-model/verify-target-rf-timer-native.ps1)、[native-specs](native-specs.json)。

| 原始範圍（右端不含） | 原指令角色 | 指令／bytes |
| --- | --- | --- |
| 81AA..81B0 | GP175 byte reader | 2／6 |
| 843A..8440 | GP364 byte reader | 2／6 |
| 9388..93CC | Timer start gate／MMIO | 19／68 |
| 93EE..9432 | 原buffer free／prepare／allocation tail | 24／68 |
| 9432..94CC | Timer descriptor排程，含9486與949C內部分支 | 54／154 |
| 9770..977C | 原2／250參數wrapper | 5／12 |
| 9936..99C6 | Timer state及暫存器初始化 | 48／144 |
| 9EDC..9EE2 | GP180 byte reader | 2／6 |
| 1049A..104AE | state byte clear／自我callback cancel | 5／20 |
| 16F4A..17024 | RF delay operands／ROM timer calls | 77／218 |
| 17048..170E2 | RF control與排程分支 | 58／154 |
| 17176..171C2 | RF state及callback registration/init | 29／76 |

全部325指令fresh r2、canonical與固定raw bytes一致。初次計畫心算1032B已在寫source/spec前更正為實際932B；沒有該錯誤的產品source。171BA..171C2是17176的內部返回尾段，不能另切成helper。原924C的2B C.JAL→9936、9262→17176、12B26→9432已真正defined。沒有擴讀callback13B5C／170E2或其他身分／秘密鏈。

## Timer：已確認的指令契約

- 9388先讀GP84 pointer的record byte2，再讀Timer state+4，OR後作gate。通過時依次SB state+6、SB state+5、SW state+0，SH0至40000424，fresh LHU40000400 OR1再SH。不是讀state+0當gate，也不是清整個20B。
- 93EE只在舊state+16 pointer非0時fresh讀ROM40068並呼叫，然後清state+16／+12及呼叫原93CC。其後以wrap32(raw count*6) tail ROM40070；沒有caller上限、配置成功或zero-fill保證。ROM實際型別／單位與硬體效果仍未綁定。
- 9432以unsigned raw32<=19分支：配置operand=(N+1)*6，寫N筆halfword [3000,40,80]，最後sentinel只SH0，該末筆餘4B未由本體初始化。不能補成全零buffer。
- raw32>19走另一條路徑，呼叫93EE的count為2，將原rawcount經SH截16寫+2，並以原SH順序寫其他欄位。兩條路徑都先保存returned pointer再測null；失敗直接原epilogue，不合成成功。
- 9936向ROM40048傳clear operand20到既有state2000BEBC，保留fresh ROM及MMIO次序。分母為1000000，prescaler取low16((raw clock/1000000)-1)，沒有低clock飽和；不宣稱實體clock或bus rate。
- 1049A只clear原2000BFB4 byte，之後把自身1049A的函式位址送往原908E cancel tail。自我位址是實際函式symbol，不是硬編舊absolute常數或dummy。

## RF：已確認的指令契約

- GP175／364／180是本輪可確認的byte位置；未將它們直接命名為特定車輛或免打擾功能。
- 17048保留完整raw a0到s0，與SB到GP364的低8bit不同。例如raw a0=256且GP175 gate通過時，SB結果為0，後續s0仍非零；不能先bool化。
- 16F4A對record3 low nibble的兩次fresh讀取不能合併：第二讀若成15會另改為1。ROM40038、兩次ROM40058與GP365讀取均依原次序fresh；第二個40058走tail JR。
- 保留REMU分母1001／2001／5001、乘1000與DIVU625的原32bit計算。從nibble推得的條件性數值界，依賴原caller的callee-saved s0／s1假設；resident ROM實際clobber、單位與效果未證。沒有宣稱實際毫秒或排程成功。
- 17048非零路徑先讀GP175 gate，之後依record7&7決定是否tail ROM40058；早ret可保留前一callee的a0。零路徑先fresh兩次ROM4005C，再呼叫9102(opaque13B5C,0,20,0)，最後a0=0 tail1049A。返回值不能統一改成bool或成功。
- 17176以原ROM40048 clear operand1到GP364，ROM40080註冊opaque170E2，僅以SB低8bit保存handle到GP365。未啟動分支原a0仍是完整registration結果；啟動分支才以原參數tail17048。沒有新增invalid-handle guard或成功假設。

以上為原指令與條件資料流事實。ROM／SDK只有條件性參考，不能把相似暫存器、函式角色或計算式當作原機實測。

## 重定位與共用本體

17直接邊＝7條4B JAL-ra＋3條4B JAL-x0＋4條2B C.JAL＋3條2B C.J。14PC pairs為6I／8S，合計45reloc。逐項核原目標、rd／寬度、opcode/register bits、addend、HI／LO型別與LO own anchor。

104A2／104A6自我pair明確使用標準HI20／LO12_I .reloc，實際ELF存在兩筆且指向本輪1049A body；沒有接受assembler提前省略reloc。Timer state原2000BEBC及addends0／4／5／6／12／16沿用既有UND；新state2000BFB4與callback13B5C／170E2維持明確UND。兩data基址距248B只是位址事實，未據此建立struct或alias配置。沒有新增allocated RAM／RO。

三個新增GLOBAL／HIDDEN STT_FUNC alias各同section/value/size，無重複code：[peripherals](../../experiments/tsl9-contract-model/src/target_peripherals.c)的93CC完整34B、[can_transmit](../../experiments/tsl9-contract-model/src/target_can_transmit.c)的8214完整42B、[rf_queue](../../experiments/tsl9-contract-model/src/target_rf_queue.c)的908E完整116B。原七alias保存；GPIO9A02／scheduler9102沿用既有alias。

36UND＝21layout/data＋7directcallee＋8候選callback-address refs。三入口閉合同時揭露一data及兩callback refs，總數不變不是剩餘功能數，也不是已能final link。

## 實際驗證

[staging](verification-staging.json)、[目的地驗證](destination-verification.json)、[Timer獨立審查](independent-timer-init/final-audit.json)、[RF獨立審查](independent-rf-init/final-audit.json)。

- 新unit兩語真RED exit1／各12body mismatch，2628B；GREEN各5584B SHA256 8a4eb1801c58a1dc1911b1bdd59ad511f95d184fe67b9b0d7d7dd367431d07dd，3public／9UND／45reloc。
- 三個alias module共六語言run的RED只缺各自新alias，原6／17／11body全相符；六GREEN全通過，額外68個舊body checks。
- periph兩語4284B SHA256 bc448c0e4b4954dde6e36ccfdbcc8fa72b330b0b3b039cc6a790b2c1be8c720f；tx6580B SHA256 8093a29be70275c35d2cc7769b0c6dedf61a00194e9e7ee7622ed7c8bba03875；queue6416B SHA256 e2c7caaf6951b47449dcdda6d8d4b097da6a17794d7c13fe2a572915b7d21ceb。
- 17物件platform C58520B SHA256 c23a7063d064c54f341fa71bf900c15bbf81fe7ba645fe2c152a755b028c3399；C++58640B SHA256 7a50bcdc765f5906c73f826d3f01b8827c652a04e593471121361554e7055c0a；37public＋10hidden／36UND／472reloc。
- 舊170physical／177FUNCnames逐body literal保存，原七alias與vector82word／62refs、MEPC及全部353B allocated readonly data保留。新182physical／192FUNCnames；十六舊raw中十三SHA不變，三個alias容器舊body／reloc／data另證保存。
- staging四主run與目的地五run（含integrity）各366body checks及兩AD readonly checks；另有上述68alias unit checks，不是整個BIN覆蓋率。Parent native readonly preflight十組全部通過。
- 覆寫產品保留十二份精確備份，歷次封存不改。[alias RED snapshots](alias-red-snapshot-identities.json)有九份原件身份，可對兩語actual RED source guards逐一核對。

新C source SHA256 bda59c199a7f692694c272a4c775ab876a172b3269d334f6ae7b5793c912f977。固定Runtime76800B SHA256 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc；BOOT12288B SHA256 650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb。仍為server V4.1.00，不是原機V4.1.60 dump。

[原機必要條件](native-target-status.md)仍缺MCU／PCB、原機差異、ROM／RAM／IRQ／stack／callback ABI、完整功能依賴、final link／placement與BLE OTA。無原或重建target執行／模擬、網路、上傳、身分／秘密資料或硬體操作。
