# R47：CAN 路由設定與兩條濾波器執行鏈

上一輪分類為progress：R46實際交付264產品檔、226分析檔、12備份，17物件平台。當前manifest f8158c65…fd522fb、delivery0422fb77…aa9cd91及verification760ec8b4…6f709e已實際讀取。R46完整唯讀auditor本輪再次actual exit0，264/226/12、14native物件、23歷史封存包、2902manifest身份與94連結均通過。此輪不宣稱最終目標完成。

## 目標與範圍

完整目標仍為C／C++可由原藍牙OTA寫入原硬體的BIN。本輪移植實際被entry CAN consumer呼叫而仍UND的1290A，完整接上channel0內建CAN濾波器與非0 SPI濾波器兩條鏈。5完整函式／254指令／730B，9條4B直接JAL（含2條rd0 tail），無PC pair。

- 12780..12820：14-bank filter descriptor與原ROM clear/copy。
- 1290A..1291C：raw channel0走12780，其他rawchannel尾呼16A38。
- 165CC..1660A：原stack halfword查表、GP363及兩種ROM tail；不加入合法channel限制。
- 16A38..16B20：原byte-wrapped gate、12B copy cap、六條SPI濾波器，含16B1E早ret。
- 188F6..189F8：原CAN filter MMIO操作，含189AE之後所有分支。

右端不含。165CC是尚未移植的真依賴，因此納入；既有16652／16750／167A4以3個strong hidden alias共用TX原本體，不複製code。新unit預期1public/3UND/9reloc；18物件平台預期38public+13hidden、35UND/481reloc、187physical/200FUNCnames。預期只是待實際證實的假設。

## 工作與驗證

1. 嚴格核對R46產品264檔，保存8份會變動的舊檔。stage精確複製；Runtime／BOOT／canonical保持原hash。
2. 本輪5ranges以fresh r2逐指令與canonical/raw交叉核對；先編寫嚴格unit oracle及RET-only RED，再實作C11/C++17 GREEN，保存真exit code。
3. TX3alias先做missing-alias RED，舊17body須仍PASS；加入alias再GREEN，驗GLOBAL/HIDDEN/STT_FUNC同section/value/size。
4. 18物件整合，閉合原12B3C及12B56之1290A real-callee；驗舊182physical/192names、10hidden aliases、353B RO及82/62向量不變。新5body與全部9rd/width/reloc獨立驗證。
5. 依官方REA Step6分工：CAN descriptor/HAL與route/SPI/ROM互相獨立覆核，各保留來源、結論、未知；只於actual product-copy後seal。
6. 目的地實際5check、manifest/備份/歷史包/連結與finalaudit通過後交付到re-tsl9，保留原分析。

## 邊界

離線靜態分析、host checker及交叉編譯而已。禁止原或重建target執行／模擬、網路、BLE/CAN/UART/SPI/Flash及外傳。保留raw32算術、lowbyte/halfword截位、fresh ROM/MMIO讀、return/tail、無限等待及partial stack初始化；不補dummy、不猜RAM／ROM表、物理時間或硬體成功。來源仍server V4.1.00，原機V4.1.60未知。13EFC/13F00、13E6A、19736/18CAA、935C/9312/9298、87C4/85E2及opaque16C6C/13B5C/170E2 bodies不讀。完整替代／混合下層與MCU/PCB問題保持未決。
