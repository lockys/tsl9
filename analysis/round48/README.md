# R48：啟動設定載入與預設值持久化的 C／C++ 重建

原12FDC啟動callee已接到13函式／395指令／1222B的真實實作，整合為19物件RV32執行層。C11／C++17編譯、原指令與重定位核對通過；函式以明確RV32組語保存寄存器契約。仍沒有可在原機啟動或BLE OTA燒錄的BIN。

## 來源與完整範圍

[程式](../../experiments/tsl9-contract-model/src/target_settings_load.c)、[介面](../../experiments/tsl9-contract-model/src/target_settings_load.h)、[unit verifier](../../experiments/tsl9-contract-model/verify-target-settings-load-native.ps1)、[native-specs](native-specs.json)。

| 原範圍（右端不含） | 角色 | 指令／bytes |
| --- | --- | --- |
| 12C5E..12C90 | writer／page call | 16／50 |
| 12C90..12D06 | default及writer tail | 38／118 |
| 12D06..12D38 | writer／page call | 16／50 |
| 12D38..12D68 | default及writer tail | 17／48 |
| 12D68..12D9A | writer／page call | 16／50 |
| 12D9A..12E72 | default及writer tail | 75／216 |
| 12E72..12EA4 | writer／page call | 16／50 |
| 12EA4..12EF6 | default及writer tail | 28／82 |
| 12EF6..12F28 | writer／page call | 16／50 |
| 12F28..12F58 | default及writer tail | 17／48 |
| 12F58..12F8A | writer／page call | 16／50 |
| 12F8A..12FDC | default及writer tail | 31／82 |
| 12FDC..13124 | loader，含13116及1311E內部分支 | 93／328 |

13exact ranges fresh r2、canonical及固定raw bytes逐條相符。13124以後不納入。最初plan caller位址誤寫923E，已用R36實際calls metadata核對為9242、offset20，並在實作前更正；原指令與oracle未受影響。固定來源仍server V4.1.00 Runtime，原機V4.1.60不同尚未取得dump。BOOT／Runtime／canonical完整hash保持原值。

## Loader：已確認的原指令契約

| SRAM原基址 | 原source operand | copy length operand | 檢查 |
| --- | --- | --- | --- |
| 2000C298 | 08077A00 | 112 | +12..15四bytes |
| 2000C490 | 08077900 | 256 | +255 LBU==90 |
| 2000C308 | 08077800 | 256 | +255 LBU==90 |
| 2000C590 | 08077700 | 256 | +255 LBU==90 |
| 2000C690 | 08077600 | 256 | +255 LBU==90 |
| 2000C408 | 08077500 | 133 | +132 LBU==90 |

六次均fresh讀ROM4004C provider。以上是參數與位址事實，不證明ROMcopy成功、byte單位、Flash alias或記憶體可用性。

- C298的檢查是每byte unsigned((byte-32)&255)<=94，按順序檢查四byte；第一invalid直接呼叫12F8A，之後繼續載入後五區，不重驗。不得改成固定長度字串、NUL終止或另一套字元規則。
- 後五區各fresh讀marker，等於90時略過對應default；否則呼叫原default。最後invalid路徑還原RA／SP後tail12F28；valid路徑正常RET，保留最後ROM呼叫實際a0。不能統一為成功或bool。
- 12F8A寫C298前三個word後，fresh讀RAM[gp84]作另一dest，再加12呼叫ROMcopy、length operand4。沒有證據可將該pointer直接替換成C298。常數1A334只保留opaque外部引用，不取其內容、不寫入source／報告／日誌。
- 六SRAM基址各有明確UND。相同基址的offset0／4／132／255沿用同symbol及addend；未據相鄰數值建立struct、alias配置或分配RAM。

## Default／writer：已確認的原指令契約

- 各default呼叫fresh ROM40048，fill operand0、length112／133／256。之後明確的word／halfword／byte store與次序原樣保存；不把clear參數當作已成功清零。
- 12D9A及12EA4在clear後仍fresh讀word並保留原bit mask，再OR原常數。即使推測provider像memset，也不能將這些LW或mask折成常量。
- 六writer均frame272B、保存RA於sp268。向fresh ROM4004C複製到sp，然後以原Flash operand與sp作source呼叫既有9B6C完整64B；沒有新增清尾或成功判斷。
- 四writer的copy operand256；兩writer的operand133／112。按原下層page helper固定64次LW（256B）讀取範圍，短copy後的123／144B未由writer本體初始化。若ROMcopy是推定的bytecopy，133情況word132只覆蓋首byte；這是條件性靜態範圍分析，未執行來觀察資料或Flash效果。不能擅自補零。
- 9B6C原Flash status polling、unlock／program／lock、無額外timeout及raw返回契約維持既有R39證據；未宣稱實體Flash位址、wait成功或ROM callee-saved行為。

## 重定位、共用與保存

18條4B直接JAL＝11rd1／7rd0 tail，26組全為I格式PCpairs，合計70reloc。逐筆核R_RISCV_JAL、原rd／寬度／目標、HI20型別23／LO12_I型別24、相同register bits、addend及LO own-anchor；沒有放寬mask。opaque常數pair同樣有真UND reloc，未用dummy bytes或舊absolute位址代替。

[config_storage](../../experiments/tsl9-contract-model/src/target_config_storage.c)新增一個GLOBAL／HIDDEN／STT_FUNC alias，共用9B6C同section/value/size完整64B，不複製code。原9242→12FDC已真defined。41UND＝28layout/data＋5directcallee＋8callback-address refs；增加7data refs來自六RAM與一opaque常數，不能拿UND總數當功能完成率。

兩語unit7236B、SHAc499e155…e3c4ba4a，1public／8UND／70reloc。19物件platform C66936B SHA89f8899b…26914926、C++67056B SHA58963e8e…03c148d，39public＋14hidden／41UND／551reloc。200physical／214FUNCnames；舊187physical／200names與13alias的body、type/bind/visibility/size全保存。十八個舊raw中十七SHA不變，config_storage只因alias改容器，原body／重定位另證。353B RO、82向量words／62pointerreloc與MEPC契約皆保存；無新allocated RAM或RO。

## 實際驗證與界限

[staging](verification-staging.json)、[父方native audit](parent-staged-native-audit.json)、[目的地驗證](destination-verification.json)、[Default獨立審查](independent-settings-defaults/final-audit.json)、[Loader獨立審查](independent-settings-loader/final-audit.json)。

- 新unit兩語真RED各exit1／13body fail；GREEN各exit0，13body／70reloc均符。
- config missing-alias RED各exit1，只缺1alias且舊10body全PASS；GREEN兩語exit0、2public／1hidden／2UND／11reloc、3436B，SHA42e03db5…a893a588。四runs額外40舊bodychecks。
- 主404checks＝兩語unit各13＋兩語platform各189（186grouped bodies＋2IRQ＋1image-entry），另有兩份13B廣告readonly data核對；不是完整BIN覆蓋率。
- 父方六個staging green ELF首次audit通過；兩份獨立worker各重編譯、核raw／PCpair／原依賴與metadata保存，finalseal只在actualproductcopy之後。

以上均離線static／host checker／cross compilation／ET_REL。沒有原或重建target執行／模擬、網路、BLE/CAN/UART/SPI/Flash或外傳。原機MCU／PCB、resident ROM、RAM／GP／stack／IRQ、完整功能、V4.1.60差異、final ET_EXEC／short jumps／映像metadata與checksum／BOOT及BLE OTA仍未證。完整替代／混合下層仍未選定，不擅自決定；不可將ET_REL刷入原機。
