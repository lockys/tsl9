# R45：CAN 與 SPI 周邊初始化的 C／C++ 原生重建

新增兩個初始化入口與五個直接helper，7完整函式／387指令／1084B，接到16物件RV32執行層。兩語freestanding編譯均通過；函式內以明確RV32組語保存原契約。目前只有ET_REL靜態重建，沒有可在原硬體啟動或藍牙OTA燒錄的BIN。

## 範圍與來源

[程式](../../experiments/tsl9-contract-model/src/target_bus_init.c)、[介面](../../experiments/tsl9-contract-model/src/target_bus_init.h)、[unit verifier](../../experiments/tsl9-contract-model/verify-target-bus-init-native.ps1)、[native-specs](native-specs.json)。

| 原始範圍（右端不含） | 原指令角色 | 指令／bytes |
| --- | --- | --- |
| 12B9C..12C5E | CAN initializer，含RET後兩條clock分支尾段 | 62／194 |
| 16DAC..16F26 | SPI及相關GPIO／計時器／外部中斷設定 | 126／378 |
| 18804..188F6 | CAN控制與timing descriptor套用，含六個RET後尾段 | 99／242 |
| 18B70..18BDA | 外部中斷mask／trigger configuration | 44／106 |
| 18D9E..18DCA | GPIO route field RMW | 16／44 |
| 19418..19472 | SPI halfword register configuration | 29／90 |
| 19472..19490 | SPI enable-bit RMW | 11／30 |

全部387指令由fresh r2、canonical與固定raw bytes逐項相符。沒有擴入callback16C6C、相鄰Flash／UID helper或身分資料鏈。舊9252→12B9C、925E→16DAC現在真正defined；不是用Host模型或dummy補成功。

## 已確認指令與資料流

- 12B9C以fresh ROM40048分別傳clear operand384到原2000C034、228到原2000C1B4，兩次ROM function pointer分開重讀。僅記caller operand；實體ROM ABI、單位與完成效果仍未證。
- CAN stack descriptor先經既有8518清32B。GP+112原word為120000000時選halfword10、144000000選12、96000000選8，其他保持0。未直接聲稱實際clock或bus baudrate。
- 18804將raw u16 descriptor0轉32bit後減1，沒有mask。未知clock的0因此產生FFFFFFFF並OR入timingword，維持原指令而未增加fallback。
- CAN兩階段poll各有65536軟體iteration budget，離開loop後都有額外fresh status reread；最後回值只取最後fresh bit0反相，不能用先前read替代。這不是毫秒或硬體成功證明。
- 六個flag-word處理維持交錯次序：先讀下一descriptor word，再寫目前控制暫存器；set／clear分支都fresh讀control0，不合併RMW。完整RET後branch tails保留。
- 12B9C不依18804的0／1回值分支，仍fresh LW40006414、OR2、SW；a0之後未改，經尾聲把helper回值帶回。忽略回值判斷不等於將回值丟棄，更不代表成功。
- 16DAC的DIVU分母固定8000000。clock word低於該值時quotient0，減1後截低16為FFFF，再fresh LHU後右移成7FFF。保留原integer wrap、讀寬與順序，不改成飽和或安全預設。
- 16DAC交給19418的SP12..29共18B均由原SW／SH初始化，不能稱作部分未初始化。19418依offset0、2、4、6、8、10、12、14讀八個halfword，OR上原control0&3040後SH；control+28清bit11；input+16寫control+16。19472依原非零／零a1分支設定／清除bit6。
- 18B70保留兩次fresh record0、原mask／trigger選擇及raw register offset，沒有假設輸入enum一定合法。18D9E只對原a1低位決定欄位位置，a0值沒有新加clamp。硬體名稱及效果仍須實體／ROM證據。

以上為固定原指令、位址與資料流事實。硬體型號、pin功能、物理時間與成功狀態屬未確認，不能只由相似暫存器layout推成定論。

## 重定位、共用本體與記憶體

17條4B JAL加3組HI20／LO12_I共23reloc；核對rd、原目標、寬度、opcode/register bits、addend與實際LO anchor。兩data pairs分別12BAE／12BB2→2000C034、12BC0／12BC4→2000C1B4；16DCA／16DCE→16C6C僅callback-address UND，不解碼其內容。

[GPIO](../../experiments/tsl9-contract-model/src/target_scheduler_gpio.c)新增tsl9_internal_gpio_setup_9a02共用原9A02完整30B／SP-32 body；[memset](../../experiments/tsl9-contract-model/src/target_can_transmit.c)新增tsl9_internal_memset_8518共用原168B body。皆GLOBAL／HIDDEN STT_FUNC且同section/value/size，沒有複製碼；舊五alias保存。GPIO內部JAL及memset兩AUIPC0原契約另證，不把relocated bytes直接當原absolute encoding比較。

新aux原2000C1B4到舊status2000C28C差216。若且唯若原ROM clear228的單位為bytes並完成，該範圍才可涵蓋status起始後12B；這是條件推論，不是實際clear、struct大小或alias配置證明。仍保留兩個明確layout UND，沒有新增allocated RAM／RO。

36UND＝20layout/data＋10directcallee＋6候選callback refs。總數沒有下降，是因關閉兩個真正入口同時揭露一個data block與一個callback-address依賴，不能視為沒有進展或剩餘功能數。

## 實際驗證與保存

[staging](verification-staging.json)、[目的地驗證](destination-verification.json)、[CAN獨立審查](independent-can-init/final-audit.json)、[SPI獨立審查](independent-spi-init/final-audit.json)。

- 新unit真RED兩語exit1、各7body mismatch；GREEN各3780B SHA256 be7bf4bbe2cf85c1f7dbcfd8643736defba59c81d0f2b0725e50d89fe42289fb；2public／5UND／23reloc。
- 兩舊module各兩語alias RED實際exit1，只缺各自新增alias，原7／17body全相符；GREEN四run全過。sgpio3156B SHA256 1f3cf8b0007eb5da0f5a3635f1ad7980b0477975a7b53bfd4f43efee7e047a85；tx6540B SHA256 26d66615e3d7bb62b9b725c89eb766a9d75fc7c5883273cf81df683d1ce65feb。額外48個舊body checks。
- 16物件platform C53980B SHA256 329ef2c3ca3a95fb42dc3cddfa4ceee4fbfbcf09f03c669907f8a0cd3d0f5cac；C++54100B SHA256 f55b548ec4e84d807c543fb50f355ff99a8563b5442a23ebcc72c193edecf67c；34public＋7hidden／36UND／427reloc。
- 舊163physical／168FUNCnames逐body literal保存，原五alias與82word／62ref vector、MEPC與全部353B allocated readonly data保留。新170physical／177FUNCnames；十五舊raw中十三SHA不變，只有sgpio及tx因新alias改容器hash，舊實體body與重定位另證保存。
- staging四主run與目的地五run（含integrity）各332body checks、兩AD readonly checks；另有上列48alias unit checks，不是整個BIN覆蓋率。所有覆寫產品保留十份精確備份，歷史封存不改。
- [RED snapshot身份](alias-red-snapshot-identities.json)記錄初次複製路徑表達式錯誤而沒有複製檔；加入alias前已以終止錯誤模式精確重建六份snapshot，並與兩語實際RED source guards逐SHA相符。

固定來源仍是server V4.1.00。Runtime76800B SHA256 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc；BOOT12288B SHA256 650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb。新C source SHA256 7224e3b6b2a09a49acb1f2a57a541f1e44543ac8789cf0960e0e72716cd21ff0。

[原機必要條件](native-target-status.md)仍缺MCU／PCB、原機V4.1.60 dump、ROM／RAM／IRQ／stack／callback ABI、完整依賴、final link／placement及OTA。沒有原或重建target執行／模擬、網路、上傳、敏感身分資料、BLE/CAN/UART/SPI/Flash或硬體操作。
