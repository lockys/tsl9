# R49：功能初始化總入口與實際 ROM-clear 相依鏈

上一輪分類progress：R48交付274產品檔／181分析檔、8備份與19物件平台。當前manifest c7a1feb9…b1cd823、deliverybc004729…c20fed2、verificationc5901a94…f42f77ce均已實際讀取。本輪stage再逐檔核全部274舊檔；R48前次finalaudit既有封存證據保存，不誤稱重新跑過。

完整目標仍為可由原藍牙OTA寫入原硬體的C／C++ BIN，尚未完成。本輪優先閉合啟動925A→1524E，保留其27callee順序與原ROM效果邊界。

## 原範圍及實作

27新函式／241指令／746B，所有右端不含：
- A2A0..A2B2
- A936..A94C
- AED6..AEEC
- AF18..AF66
- B060..B072
- B46A..B480
- C25A..C270
- C516..C544
- CD08..CD1E
- CF4C..CF62
- CFF4..D006
- D0CC..D0E2
- D39C..D3B2
- D514..D526
- D5E4..D5F6
- DF2E..DF44
- EF6A..EF80
- F6FE..F714
- F906..F918
- F9C2..F9D4
- FDFA..FE0C
- FEE4..FEF6
- 1000A..10020
- 10128..1013A
- 10A9A..10AB0
- 1524E..152D2
- 1836C..18384

1524E原26次4B JAL-ra＋最後1836C的4B JAL-x0，全部27邊。原C634已在TX17body中，透過一strong hidden alias共用其完整18B，禁止重複移植或dummy。AF18保留ROM40048→40080→4022C的完整registration／store／tail；C516保留兩次fresh clear與tail。其他simple wrapper停在真JR，不能把尾後RET或鄰接feature body算入本體。

16組I型PCpairs，預期59reloc。15RAM引用基址中，10AA6指向2000BFB0，與既有state2000BFB4恰差-4，沿用__tsl9_state_bfb4 addend-4，不猜struct或分配；另14新RAM保持獨立UND。AEEC callback只作重建位址引用，不移植body。新module target_feature_init.c/.h，以C11/C++17明確RV32指令保存；無新allocated RAM／RO。

預期unit1public/17UND/59reloc；20物件平台40public+15hidden/55UND/610reloc/227physical/242FUNCnames，須由實際ELF證明。55UND預期42layout/data＋4directcallee＋9callback-address refs；不是剩餘功能數。

## 驗證與交付

1. 原274檔guard、8份備份與精確stage，固定Runtime／BOOT／canonical身份不變。
2. 27exact ranges fresh r2/canonical/raw逐條核對；先RET-only真RED，再C/C++ GREEN，核全部calls與HI23/LO24/addend/own-anchor、負addend-4。
3. TX missing-alias RED舊17body仍PASS且只缺新18B alias，再GREEN；20物件整合驗原200physical/214names、14hidden alias、353B RO及82/62vector、原925A caller真defined。
4. 官方REA Step6獨立問題分工：RAM/ROM clear wrapper邊界與重定位；orchestrator/GP wrappers、AF18 registration與C516 dual clear。各保存來源/推論/未知、自己的native證據，actualproductcopy後才seal。
5. re-tsl9目的地5checks、manifest／備份／歷史封存／link／finalaudit通過才交付R49。預期279product/202modelinputs；主486checks＝兩語unit各27＋兩語platform各216，另TX alias4runs68舊bodychecks，非BIN覆蓋率。

## 邊界

離線static／host checker／cross compilation而已；禁止原或重建target執行／模擬、網路、BLE/CAN/UART/SPI/Flash與外傳。不取opaque1A334內容或單獨hash；R48初期本機分類probe紀錄保持原交付收據，不改寫歷史。不讀敏感13EFC/13F00、13E6A、19736/18CAA、935C/9312/9298、87C4/85E2及opaque16C6C/13B5C/170E2 bodies。不把ROMclear呼叫參數當成功實證，不對registration handle截位後回讀、補invalid-handle guard或統一返回值；保留raw a0、fresh provider、GP與sregs原契約。來源仍server V4.1.00，原機V4.1.60未知；MCU/PCB、完整替代／混合下層仍未決，不擅自選定。
