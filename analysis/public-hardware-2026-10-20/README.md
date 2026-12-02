# TSL9 可能採用的硬體

查核日期：2026-10-20。這次依使用者指示查公開網頁與官方文件，並對照已保存的原始韌體；沒有呼叫非凡韌體API、上傳APK／BIN／識別資料、執行目標或操作硬體。

**目前最有力的主控候選是 WCH／沁恆 CH32V208，軟體分支為 CH32V20x_D8W。可能的主要組成是：CH32V208（含BLE及一組CAN控制器）＋MCP2515／MCP25625相容的外接SPI CAN元件＋CAN實體收發／電源／RF電路。** 這是韌體與官方規格的交叉推論，尚未取得可辨認晶片絲印、且可確認屬於本顆TSL9的PCB照片或BOM。

## 候選與證據強度

| 功能塊 | 最可能的硬體 | 證據及限制 |
|---|---|---|
| 主控／CPU | **CH32V208家族，青稞V4C、32-bit RISC-V** | 原BOOT和Runtime皆有CH32V20x BLE庫標記；官方SDK明確把D8W分支對應到CH32V208。家族推論強，但沒有證實GBU6／CBU6／RBT6／WBU6等完整料號。 |
| 藍牙 | **主控內建BLE是最合理解釋** | WCH官方CH32V208整合BLE；原映像的WCH BLE庫、ROM布局與程式路徑吻合。尚未證實本板RF匹配、天線或實際啟用的BLE版本／特性。 |
| 原生CAN | **CH32V208內建的一組CAN控制器** | 舊原生分析的CAN1 MMIO為0x40006400，與官方header對應。CAN控制器與實體收發器是不同功能，不能由此定出收發器型號。 |
| 其他CAN通道 | **MCP2515／MCP25625或協定相容晶片** | 既有SPI指令、寄存器與發送流程吻合此家族。軟體有兩個片選，但不能據此斷言本PCB一定實裝兩顆；相容driver也不能區分真實絲印。 |
| CAN收發器 | **料號未知** | MCP2515需另外的收發器；MCP25625整合收發器。故尚不能指定TJA105x、MCP256x等BOM或推算顆數。 |
| 時鐘／電源／天線 | **WCH相容時鐘、低壓電源與2.4GHz RF電路是查核方向** | SDK的D8W預設HSE為32MHz；這不證明TSL9實際晶振、時鐘頻率、穩壓器或保護IC。 |
| Flash／配置儲存 | **WCH片內Flash／DataFlash alias的關聯強** | 原程式的高位配置地址與官方SDK相容，未建立外接SPI Flash的證據；實體容量、保留區與分區仍未確認。 |

WCH官方產品摘要列出CH32V208的V4C最高144MHz、64KB SRAM、128KB Flash、BLE5.3及一組CAN2.0B；它們是系列規格，不能當成TSL9已測得的時鐘、Flash分區或實裝外設。[WCH CH32V208官方頁](https://www.wch.cn/products/CH32V208.html)、[官方英文頁](https://www.wch-ic.com/products/CH32V208.html)。

官方選型資料另有480K Flash的帶註腳項目，與產品摘要的128KB表述存在容量定義／資料版本差異；本次不猜測兩者如何分配，也不拿其中一個數字製作燒錄布局。官方不同文件／候選CH58x、CH59x的比較與版本限制詳見[一手來源筆記](primary-source-notes.md)。

## 為何CH32V208的關聯最強

本次重新直接搜尋原始檔案bytes，而非只重述舊報告：

| 來源 | 原始標記 | 檔案offset |
|---|---|---|
| TSL9 Runtime payload，76800B | `CH32V20x_BLE_LIB_V1.3` | `0x127A0` |
| TSL9 BOOT payload，12288B | `CH32V20x_BLE_LIB_V1.3` | `0x2E68` |

檔案SHA256、定位與限制存於[local-evidence.json](local-evidence.json)。字串能證明映像包含該標記，不能單獨保證晶片身分；但再對照官方SDK的D8W→CH32V208、BLE BB／LLE中斷分支及CAN1地址，形成比單看RISC-V架構更具體的關聯。[官方header固定版本](https://github.com/openwch/ch32v20x/blob/baef0054588f4826548429ff4e7a9257d752ef2f/EVT/EXAM/SRC/Peripheral/inc/ch32v20x.h)。

官方BLE ROM header也使用0x40000起點、RAM前16KB保留，與既有原映像啟動線索相容；但官方參考header是V1.40，原映像標記V1.3，不能將它們視為相同resident ROM或ABI。[官方wchble_rom.h](https://github.com/openwch/ch32v20x/blob/baef0054588f4826548429ff4e7a9257d752ef2f/EVT/EXAM/BLE/LIB/wchble_rom.h)。

對外接CAN的推論來自原生SPI分析，而非因其他專案使用同型號：WRITE／READ／BIT MODIFY指令與TX buffer布局對得上。Microchip將MCP2515列為SPI獨立CAN控制器，MCP25625則整合CAN收發器，因此僅憑協定不足以分辨兩者。[MCP2515官方頁](https://www.microchip.com/en-us/product/MCP2515)、[MCP25625官方頁](https://www.microchip.com/en-us/product/MCP25625)。本輪重讀既有driver台帳，未重新完整推導所有原生指令；觀察範圍已列入local evidence。

## 網路資料能確認及不能確認什麼

製造者的公開公告描述司令官／指揮官／6代模組具有藍牙、小程式升級及設定功能；沒有提供TSL9的MCU絲印、電源IC或BOM。同時提到多個產品，不代表它們使用相同PCB。[製造者公告](https://www.bilibili.com/video/BV1RrUhBvE9k/)、[非凡官方教程入口](https://www.iffrc.com/ffkjjc/)。

此次查核的TSL9賣場頁有一張檔名為tsl8.jpg的商品圖；本地保存的該圖已實際視覺核對，PCB印字也是TSL8。這只能排除將它誤認為本顆TSL9的實物證據，不能證明TSL9與TSL8必定相同或不同。[商品頁](https://shop.caseytungoooo.com/product/tsl9/)、[該商品圖](https://shop.caseytungoooo.com/wp-content/uploads/2025/11/tsl8.jpg)。

使用者提到的hypery11專案，其HARDWARE文件說明Flipper／ESP32替代平台；其中非凡相關分析開頭指6代模組，內容以功能／CAN訊號推論為主，沒有建立TSL9晶片BOM。不能把它的ESP32或MCP2515開發板配置直接當成TSL9硬體。[HARDWARE.md](https://github.com/hypery11/flipper-tesla-fsd/blob/main/HARDWARE.md)、[非凡相關分析](https://github.com/hypery11/flipper-tesla-fsd/blob/main/enhauto-re/FEIFAN_CAN_ANALYSIS.md)。

jfryton的韌體專案也明確以TSL6為對象；其CH32V20x說明可作同系列研究線索，不能替代TSL9實物確認。[TSL6-Firmware](https://github.com/jfryton/TSL6-Firmware)。

## 對後續重建的意義

可以將**CH32V208／D8W＋WCH BLE＋原生CAN／SPI CAN相容介面**作為目前最值得深入的候選平台，不需要因為缺少絲印就否定所有靜態分析成果。CH58x／CH59x等WCH BLE MCU只能算較弱替代假說；目前沒有比CH32V20x專屬庫／SDK布局更強的對應證據。

仍不能據此認定本顆完整料號、原機ROM版本、晶振、Flash／RAM布局或OTA相容。分析映像關聯V4.1.00，使用者截圖是V4.1.60；它不是本顆硬體的完整讀回。此輪沒有修改C/C++核心或產生可燒錄BIN。

後續最小的確認證據仍是**TSL9本體PCB正反面可讀的主晶片絲印、版號與晶振標示**；只要先確認主晶片完整料號，就能決定應沿哪個官方SDK／封裝／時鐘方向研究。這次有限查詢未找到足以替代它的直接TSL9拆機證據，不宣稱網路上全局不存在。
