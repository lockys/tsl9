# R48：啟動設定載入與預設值持久化

上一輪分類progress：R47實際交付269產品檔／177分析檔、8備份與18物件平台。當前manifest f2e13545…a4c4b69、delivery0b9b3a07…a32f1ea、verification6d4da693…18de5b9均已實際讀取。R47封存finalaudit已核269/177/8、10native物件與24歷史包；本輪stage再核全部269舊檔。

完整目標仍為可由原藍牙OTA寫入原硬體的C／C++ BIN，尚未達成。本輪優先閉合啟動12FDC的實際call依賴，保留原ROM／Flash契約，避免只減少符號卻補入dummy。

## 完整函式範圍

13函式／395指令／1222B。所有右端不含：
- 12C5E..12C90
- 12C90..12D06
- 12D06..12D38
- 12D38..12D68
- 12D68..12D9A
- 12D9A..12E72
- 12E72..12EA4
- 12EA4..12EF6
- 12EF6..12F28
- 12F28..12F58
- 12F58..12F8A
- 12F8A..12FDC
- 12FDC..13124

12FDC包含13116與1311E內部分支，13124以後不納入。各default與writer分開，不能以12D38等鄰接caller作粗略邊界。18條4B直接JAL＝11rd1／7rd0；26組I型PCpairs共52reloc，預期總70。新module target_settings_load.c/.h以C11/C++17明確RV32指令保存。

六RAM基址2000C298/C308/C408/C490/C590/C690及不取內容的1A334常數引用皆維持獨立明確UND，不猜配置、不新增RO。相同base的offset0/4/132/255要共用symbol，保留精確addend與LBU語意。既有9B6C page helper完整64B用一個GLOBAL/HIDDEN alias共用，不複製code。預期unit1public/8UND/70reloc；19物件平台39public+14hidden/41UND/551reloc/200physical/214FUNCnames，仍需實際證實。

## 驗證與交付

1. 原269檔guard、8份備份與精確stage。固定Runtime／BOOT／canonical原hash不變。
2. 13exact ranges fresh r2／canonical／raw交叉核對；先RET-only真RED，再C/C++ GREEN，核每條body、rd/width/target/addend、HI20/LO12_I與own-anchor。
3. storage alias missing-RED只缺新alias且舊10body保存，再GREEN。C/C++ unit、19物件platform驗原187physical200names／13alias、353B RO及82/62vector；原9242→12FDC須真defined。
4. 官方REA Step6獨立分工：default/writer與shared page契約；loader/offsets/ROM及stage native。只各自worker目錄，待actualproductcopy後seal。
5. 目標re-tsl9實際5check、完整manifest/歷史包/備份/link/finalaudit通過才封存R48。預期274product/199modelinputs，不是目標完成。

## 邊界

只離線靜態、host checker與cross compilation，不執行／模擬原或重建target，不連網／硬體／BLE/CAN/UART/SPI/Flash或外傳。不讀敏感13EFC/13F00、13E6A、19736/18CAA、935C/9312/9298、87C4/85E2及opaque16C6C/13B5C/170E2 bodies。常數1A334只以位址與長度引用，不將內容寫入source、報告或日誌。不把ROM clear/copy參數當成功實證；保留partial stack、fresh reads、原無限wait、return/tail與raw條件。來源仍server V4.1.00、原機V4.1.60未知。完整替代／混合下層與MCU/PCB問題仍未決，不擅自選定。
