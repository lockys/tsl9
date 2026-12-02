# R45：CAN／SPI 初始化原生依賴閉合

前輪分類為 progress：R44已交付254產品檔／166分析檔與兩份獨立封存，實際唯讀auditor重跑PASS。目標仍是可供原硬體BLE OTA的C／C++ BIN，未完成；本輪選擇會影響boot init及最終link的實際依賴，不以ET_REL當最終成果。

## 問題與證據

1. 原12B9C CAN initializer與16DAC SPI／周邊initializer缺body：讀固定Runtime指令、fresh r2結果及完整函式邊界（含RET後分支尾段），移植兩入口與五個直接helper。
2. 9A02 GPIO setup與8518 memset已有完整本體：以strong hidden alias共用同section/value/size，不複製、不stub。新增aliases預期30B／168B，必須實際核對。
3. 原CAN slots 2000C034與第二clear block 2000C1B4保留符號。後者與舊status2000C28C差216的位址關係可靜態計算；不擅自配置RAM或宣布physical ROM fill成功。
4. 16DCA callback-address pair精算到16C6C，保持opaque UND。只有其位址引用屬本輪，不擴讀callback、身分／secret鏈或相鄰Flash helper。
5. C11／C++17實際RED/GREEN、兩alias缺失RED/GREEN、16object platform及舊函式／alias／vector／RO保存；獨立worker各自核CAN init與SPI init邊界／資料流／原位元。
6. 精確備份所有覆寫檔，維持R23..R44封存；更新同一目的地re-tsl9並重跑實際目的地驗證、final read-only audit。

## 固定範圍（右端不含）

12B9C..12C5E、16DAC..16F26、18804..188F6、18B70..18BDA、18D9E..18DCA、19418..19472、19472..19490，共7body／1084B。指令與reloc數由actual canonical／fresh／ELF驗證，不由計畫硬湊。

## 執行限制與未證條件

只讀原Runtime／BOOT、編譯自寫target C／C++與ld.lld -r及靜態ELF/r2。無網路/API、上傳、套件安裝、原／重建target執行或模擬、BLE/CAN/UART/SPI/Flash或硬體動作。不得讀取secret 13EFC/13F00、dispatcher13E6A及19736/18CAA、935C/9312/9298、87C4/85E2身份鏈本體。R23 full replacement／hybrid與MCU／PCB問題仍未答，不自行選擇。

固定server V4.1.00不等原機V4.1.60。ROM/RAM/IRQ/stack／callback ABI、final placement／short jumps、完整功能及OTA相容性仍須逐項證據；沒有可燒錄BIN前保持goal active。
