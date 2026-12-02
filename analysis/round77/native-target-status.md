# R77 原機與可燒錄條件

目標仍是可由原藍牙OTA寫入原硬體的BIN；目前只有C/C++原生靜態object與host模型，沒有可燒錄BIN。13→11個memory UND是實作進展，不能視為原機相容性完成。

已確認原C99E byte lookup的兩個PC-relative來源有首次讀取前的界限，已加入432B真原資料聯集。618個函式本體與4591重定位保持，所有174份舊C/H原始前綴仍在。19D10不能由被覆蓋的前16B供應；它已知的row5路徑須offset80..95。

| 仍未解析資料 | 還缺的證據 |
| --- | --- |
| 19D10 | CD9C之前row必須有界；CDDA mask的是另一個register，不能限制真row。raw U8可產生offset4095 |
| 1A18C | 104F4前GP+328≤15的入口不變量；否則第二byte可達offset273 |
| 1A7C8 | A06C前GP+184≤3的完整writer不變量；raw U8 halfword window可達512B |
| 1A2D0 | 11EC8前GP332..335各為0／1且狀態穩定，另須ROM operand單位／讀取ABI |
| RF lookup1A76C | 17606前GP+370≤6的完整writer不變量；raw U8 word window可達1024B |
| 19A78、service callbacks19A94、1A300、1A30C | 候選header各有三callback fields，模型各12B；caller未讀descriptor，不是實際provider讀取extent證明 |

另有`__tsl9_rom_entry`（0x40000）與`__tsl9_stack_top`（候選0x20010000），共11 UND。嚴格最終link保留全部fatal錯誤，不造假provider、不填零、不忽略unresolved。

上述index條件是採用較小資料視窗需要的證據；部分raw U8路徑也可能以較大有限視窗處理，但仍須另證全部使用域、原artifact coverage及與既有RO的重疊整合，不能把尚未採用該方案當成不存在可行靜態工作。

本機既有公開WCH revision64be955的V1.30候選資料及V1.40 header只屬候選。原程式21B版本prefix可接受V1.30，無法建立實體ROM identity。header flash-library區與被搬入RAM的helper不能憑名稱宣稱為physical ROM。R77沒有重新下載、執行或將候選指定成硬體真實provider。

既有下載的BOOT是12288B OTA payload，不是含0x0000..0x0FFF rootloader及resident library的完整dump。未知原機MCU/PCB/晶振、RAM0/4/8與IRQ/stack ABI、完整啟動／image-selection契約、最終VMA/LMA與原OTA封裝/接受流程仍須實際來源或原機證據；一般header、編譯成功與靜態一致性不能代替。

固定原artifact為API當時提供的V4.1.00，不能用作截圖V4.1.60的實機備份。維持離線，未接觸原硬體；後續需先證明其餘資料／ABI邊界，再取得必要原機條件，方可評估最終BIN及原OTA相容性。
