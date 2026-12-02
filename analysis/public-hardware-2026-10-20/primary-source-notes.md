# TSL9／非凡司令官：公開硬體來源筆記

研究日期：2026-10-20（Asia/Taipei）。本筆記只記錄公開資料研究；本機 TSL9 韌體對照由主報告另行處理。查閱限於公開網頁、原作者 GitHub 與 WCH 官方文件；未呼叫模組供應商 API、下載供應商韌體、連接 BLE／車輛或傳送 UID／VIN。

## 結論與證據強度

**本次有限搜尋沒有找到可確認屬於 TSL9／司令官該版本的 PCB 正反面照片、可讀 MCU 絲印或原廠 BOM。因此公開資料尚不能確認 TSL9 的實際 MCU 或完整料號。** 這是本次調查結果，並非宣稱網路上不存在相關證據。

- **官方規格：** CH32V208 是內建 BLE 與 CAN 控制器的 WCH RISC-V MCU；官方 SDK 明確把 `CH32V20x_D8W` 對應到 CH32V208。這使其成為可供韌體交叉比對的候選，仍不能單獨證明 TSL9 採用它。[WCH 產品頁](https://www.wch.cn/products/CH32V208.html)、[官方 SDK 型別標頭](https://github.com/openwch/ch32v20x/blob/main/EVT/EXAM/SRC/Peripheral/inc/ch32v20x.h#L17-L35)、[官方 EVT 索引](https://github.com/openwch/ch32v20x/blob/main/EVT/CH32V20x_List_EN.txt#L18-L21)
- **原作者研究：** `jfryton/TSL6-Firmware` 的對象自述是 TSL6、WCH CH32V20x RISC-V，並非 TSL9。可作同產品家族的公開研究線索，不能當作 TSL9 實物鑑定。[作者 README](https://github.com/jfryton/TSL6-Firmware#tsl6-firmware-archive-and-reverse-engineering)
- **原作者推論：** `hypery11/flipper-tesla-fsd` 的非凡分析明指第六代模組，開頭與各段使用「likely mechanism」，並列推論來源；所讀文件未提供 TSL9 PCB、晶片絲印或 BOM。[FEIFAN_CAN_ANALYSIS.md](https://github.com/hypery11/flipper-tesla-fsd/blob/main/enhauto-re/FEIFAN_CAN_ANALYSIS.md)
- **未知：** CH32V208 的哪個完整 SKU、是否存在其他 MCU、外接 CAN 晶片型號與數量、CAN 收發器、Flash、電源 IC、晶振實裝值及 PCB 版本。不得用 TSL1／2／6／8 的照片或同功能模組補成 TSL9 實證。

## 公開資料到底證明了什麼

| 來源 | 可支持的內容 | 證據邊界 |
| --- | --- | --- |
| [WCH CH32V208 官方產品頁](https://www.wch.cn/products/CH32V208.html)與[官方 GitHub README](https://github.com/openwch/ch32v20x#32-bit-wireless-risc-v-mcu--ch32v208) | CH32V208 系列的 CPU、BLE、CAN、記憶體及封裝能力 | 晶片供應商規格，沒有聲明 TSL9 採用它 |
| [WCH 官方 `ch32v20x.h`](https://github.com/openwch/ch32v20x/blob/main/EVT/EXAM/SRC/Peripheral/inc/ch32v20x.h#L17-L35) | D8W 對應 CH32V208，SDK 對 D8／D8W 預設外部高速時鐘為 32 MHz | SDK 分類與編譯預設，不是實板量測，也不是完整訂購料號 |
| [WCH EVT 官方索引](https://github.com/openwch/ch32v20x/blob/main/EVT/CH32V20x_List_EN.txt#L18-L48) | D8W 啟動檔適用 CH32V208；BLE 範例明列只適用 D8W | 可供韌體來源比對，不證明 PCB 實裝 |
| [jfryton 的 TSL6 研究](https://github.com/jfryton/TSL6-Firmware) | 作者保存 TSL6 韌體與靜態研究，稱目標為 CH32V20x | TSL6 的作者判讀，不能外推 TSL9 的晶片型號；本次沒有執行其下載工具／範例 |
| [hypery11 的非凡分析](https://github.com/hypery11/flipper-tesla-fsd/blob/main/enhauto-re/FEIFAN_CAN_ANALYSIS.md) | 作者對第六代非凡產品功能與公開 CAN 訊號的推測 | 功能研究，沒有本次所需的 TSL9 實板識別證據 |

未將公開 README 中的模組識別資料、VIN、MAC、供應商 API 範例帶入此筆記或任何請求。

## 候選 MCU 官方規格對照

以下是晶片規格，**整張表都不是 TSL9 實裝表**。CH582／CH592 的細節以本次取得的官方 V1.9 技術手冊為準；這些手冊與部分現行產品摘要存在版本差異。

| 項目 | CH32V208／D8W 候選家族 | CH582（以 M／F 型號為例） | CH592（以 X／F／A／D 型號為例） |
| --- | --- | --- | --- |
| CPU | 32-bit RISC-V，青稞 V4C，最高 144 MHz | 青稞 V4A、RV32IMAC；V1.9 的 Fsys 範圍最高列到 80 MHz | 青稞 V4C、RV32IMAC；V1.9 的 Fsys 範圍最高列到 80 MHz |
| Bluetooth | 現行官方產品頁 BLE 5.3；2 Mbps BLE 模組 | 現行 WCH 索引列 BLE 5.3；共用 CH583／CH582 V1.9 手冊首頁寫 BLE 5.0，須保留版本差異 | BLE 5.4，1／2 Mbps |
| CAN | 系列摘要列 1 個 CAN 2.0B active 控制器；不等同內建實體 CAN 收發器 | 官方周邊表及所讀手冊沒有列 CAN 控制器；若用於 CAN 模組，需另查外接介面 | 官方周邊表及所讀手冊沒有列 CAN 控制器；若用於 CAN 模組，需另查外接介面 |
| Flash | 產品頁與官方 README：128 KB；官方產品選型總表另顯示 480K 且附註腳，見下節 | 512 KB 總 Flash：448 KB CodeFlash + 32 KB DataFlash + 24 KB BootLoader + 8 KB InfoFlash | 512 KB 總 Flash：448 KB CodeFlash + 32 KB DataFlash + 24 KB BootLoader + 8 KB InfoFlash |
| SRAM | 官方摘要 64 KB | 32 KB = RAM30K + RAM2K | 26 KB = RAM24K + RAM2K |
| 封裝 | 系列合計有 LQFP64M／QFN68／QFN48／QFN28；完整料號要另外選 | CH582M：QFN48；CH582F：QFN28 | CH592X：QFN32；CH592F／A：QFN28；CH592D：QFN20 |
| 高速晶體／時鐘 | 官方 SDK 的 D8W `HSE_VALUE` 預設 32 MHz；CPU 主頻可由時鐘樹產生 | 手冊 HSE 32 MHz、PLL 480 MHz，再分頻為系統時鐘 | 手冊 HSE 32 MHz、PLL 480 MHz，再分頻為系統時鐘 |

表格來源：

- CH32V208：[WCH 官方產品頁](https://www.wch.cn/products/CH32V208.html)、[openwch 官方 README](https://github.com/openwch/ch32v20x#32-bit-wireless-risc-v-mcu--ch32v208)、[官方時鐘／型別標頭第 17–35 行](https://github.com/openwch/ch32v20x/blob/main/EVT/EXAM/SRC/Peripheral/inc/ch32v20x.h#L17-L35)。表中的系列能力不能自動套用到每個封裝的所有可用腳位。
- CH582：[WCH 官方 CH583DS1_en.PDF V1.9](https://github.com/openwch/ch583/blob/main/Datasheet/CH583DS1_en.PDF)，PDF 第 1–2 頁為功能、記憶體及型號表；PDF 第 44 頁／手冊第 42 頁明列 `Fsys range` 到 80 MHz；PDF 第 140 頁／手冊第 138 頁為 HSE／PLL 規格。[現行 WCH BLE 產品選型索引](https://www.wch.cn/products/productsCenter/mcuInterface?categoryId=74)另列 CH582 BLE 5.3。
- CH592：[WCH 官方 CH592DS1_EN.PDF V1.9](https://github.com/openwch/ch592/blob/main/Datasheet/CH592DS1_EN.PDF)，PDF 第 1–2 頁為 CPU、BLE、記憶體及型號表；PDF 第 48 頁／手冊第 46 頁明列 `Fsys range` 到 80 MHz；PDF 第 154–155 頁／手冊第 152–153 頁為 HSE／PLL 規格。

### 容量與時鐘的易誤讀點

1. **CH582／CH592 的 448 KB 與 512 KB 不是必然矛盾。** 官方手冊明列總 Flash 512 KB，其中供使用者程式的 CodeFlash 是 448 KB；其他分區不能一概當成可放一般應用程式的空間。[CH583／CH582 手冊首頁](https://github.com/openwch/ch583/blob/main/Datasheet/CH583DS1_en.PDF)、[CH592／CH591 手冊首頁](https://github.com/openwch/ch592/blob/main/Datasheet/CH592DS1_EN.PDF)
2. **CH592 的 24 KB 摘要不是完整 SRAM。** 本次 V1.9 手冊寫 26 KB，由 24 KB 與 2 KB 兩區組成；[現行官方 GitHub README](https://github.com/openwch/ch592#features)也列 26 KB。[CH592 V1.9 首頁](https://github.com/openwch/ch592/blob/main/Datasheet/CH592DS1_EN.PDF)
3. **20 MHz 不應直接當 CH582／CH592 的最高 CPU 主頻。** 手冊首頁的 20 MHz 指 Flash「基本零等待」的系統頻率；時鐘章節明列 Fsys 可到 80 MHz。32 MHz 又是 HSE 參考晶體頻率，480 MHz 是 PLL 輸出，三者用途不同。[CH583／CH582 V1.9：PDF 第 1、44 頁](https://github.com/openwch/ch583/blob/main/Datasheet/CH583DS1_en.PDF)、[CH592 V1.9：PDF 第 1、48 頁](https://github.com/openwch/ch592/blob/main/Datasheet/CH592DS1_EN.PDF)
4. **CH592 的泛系列封裝列表不能取代型號表。** 官方 README 同時覆蓋 CH591／CH592，泛列 TSSOP16；V1.9 型號表中的 TSSOP16 是 CH591R，並沒有列 TSSOP16 的 CH592。[官方 README](https://github.com/openwch/ch592)、[CH592／CH591 手冊 PDF 第 2 頁及第 157 頁](https://github.com/openwch/ch592/blob/main/Datasheet/CH592DS1_EN.PDF)
5. **CH32V208 的 128 KB／480K 先保留來源差異。** [產品頁](https://www.wch.cn/products/CH32V208.html)與[官方 GitHub](https://github.com/openwch/ch32v20x#32-bit-wireless-risc-v-mcu--ch32v208)列 128 KB Flash、64 KB SRAM；[現行 BLE 產品選型索引](https://www.wch.cn/products/productsCenter/mcuInterface?categoryId=74)將四個 CH32V208 SKU 的容量顯示為 480K，附 `①`。本次未成功讀得該註腳及新的完整 CH32V208 資料手冊，因此不能斷言這是同一容量定義、修訂晶片或網頁標示錯誤，也不能拿 480K 替 TSL9 定容量。

### CH32V208 的完整料號仍未確定

[WCH 官方產品選型索引](https://www.wch.cn/products/productsCenter/mcuInterface?categoryId=74)列出以下型號與封裝：

| 完整型號 | 官方索引封裝 | 對本案的意義 |
| --- | --- | --- |
| CH32V208GBU6 | QFN28 | 候選 SKU，未見 TSL9 絲印／腳位實證 |
| CH32V208CBU6 | QFN48 | 候選 SKU，未見 TSL9 絲印／腳位實證 |
| CH32V208RBT6 | LQFP64M | 候選 SKU，未見 TSL9 絲印／腳位實證 |
| CH32V208WBU6 | QFN68 | 候選 SKU，未見 TSL9 絲印／腳位實證 |

`CH32V20x_D8W` 是 SDK 的裝置分類：官方標頭註明 CH32V208，官方範例索引亦對應 CH32V208 啟動檔。它不表示特定封裝，也不是一個可直接替代上述完整料號的料號。[官方標頭](https://github.com/openwch/ch32v20x/blob/main/EVT/EXAM/SRC/Peripheral/inc/ch32v20x.h#L17-L35)、[官方範例索引](https://github.com/openwch/ch32v20x/blob/main/EVT/CH32V20x_List_EN.txt#L18-L21)

## 對 TSL9 的合理推論與仍需的證據

**推論：** 若本機原始韌體可獨立匹配 D8W 的啟動、中斷、BLE 函式庫與周邊位址，CH32V208 比單憑「RISC-V＋藍牙」更有辨識力；因官方文件把 D8W／BLE 範例與 CH32V208 明確連結。但本筆記未驗證本機韌體，這個條件應由主報告拿原始位元組證明。[官方 SDK 型別與 HSE 定義](https://github.com/openwch/ch32v20x/blob/main/EVT/EXAM/SRC/Peripheral/inc/ch32v20x.h#L17-L35)、[BLE 範例適用範圍](https://github.com/openwch/ch32v20x/blob/main/EVT/CH32V20x_List_EN.txt#L48-L64)

**推論：** 同樣的 BLE 操作介面或 CAN 功能，無法區分 CH32V208、外接 CAN 的 CH582／CH592，或其他 MCU 組合。SDK 支援某周邊、驅動包含某條命令，均不能單獨證明 PCB 已焊上相應數量的晶片。[CH32V208 官方系列能力](https://www.wch.cn/products/CH32V208.html)、[CH582／CH583 官方周邊表](https://github.com/openwch/ch583/blob/main/Datasheet/CH583DS1_en.PDF)、[CH592 官方周邊表](https://github.com/openwch/ch592/blob/main/Datasheet/CH592DS1_EN.PDF)

要把「CH32V208 高相關候選」提升成「TSL9 實物確認」，仍缺：

1. 有來源、可辨識產品與 PCB 修訂版的 TSL9 實板照片；照片需能排除 TSL8／TSL6 或其他外殼近似品。
2. MCU 正面完整絲印、腳數、封裝尺寸，以及它與 MCU 腳位配置相容的走線證據。
3. CAN 控制器與 CAN 收發器各自的絲印及數量；避免將控制器等同收發器。
4. 晶振標示與連接位置、外接儲存與電源 IC 的標示。
5. 若使用官方 BOM／原理圖替代照片，需可核對其確實屬於同一 TSL9 版本。

目前可下的結論是：**公開官方規格能縮小並校正候選，尚不能給出 TSL9 的已確認 BOM。**

## 搜尋範圍與可重現紀錄

本次執行 10 組針對性公開網頁查詢後收斂，未進行無限探索：

1. `"TSL9" PCB CH32`
2. `"非凡司令官" 芯片`
3. `"TSL9" 拆机`
4. `site:github.com/hypery11/flipper-tesla-fsd CH32 TSL9`
5. `"TSL9" "CH32V208"`
6. `site:wch.cn CH32V208 D8W 蓝牙 CAN 32MHz`
7. `site:wch.cn CH582 CH592 蓝牙 CAN 32MHz`
8. `"TSL9" ("PCB" OR "CH32" OR "拆解" OR "拆機" OR "硬件") Tesla`
9. `site:github.com/hypery11/flipper-tesla-fsd "CH32V208"`
10. `"非凡科技" "司令官" "芯片"`

必要延伸僅沿上述原始來源與官方 GitHub 目錄查看文件。WCH 部分頁面在直接開啟時只回傳 JavaScript 殼，部分內容由搜尋索引取得；未以此聲稱已讀到完整新資料手冊。CH583／CH582 與 CH592／CH591 的兩份 V1.9 PDF 則從官方 `openwch` GitHub 下載，使用本機 PDF 文字抽取核對；未宣稱已完成 PDF 視覺排版核查。沒有使用任何模組供應商的登入、API 或非公開資料。

本次讀取的官方 PDF SHA-256（避免日後 `main` 分支文件更新造成版本混淆）：

| 文件 | 版本 | SHA-256 |
| --- | --- | --- |
| [CH583DS1_en.PDF](https://github.com/openwch/ch583/blob/main/Datasheet/CH583DS1_en.PDF) | V1.9 | `51bb1271b5f2745c9b00d5ed6c297e406c3687edb2b22ce6e44bc77be412d83b` |
| [CH592DS1_EN.PDF](https://github.com/openwch/ch592/blob/main/Datasheet/CH592DS1_EN.PDF) | V1.9 | `5a4b7ac166cbd8a1dfaf97f5c9d058bcbb1fc549f87b03e499e69f68f7e7973a` |

本次主題外的 CAN 注入、安全功能變更、車輛控制與韌體下載步驟均不在這份硬體研究範圍內。
